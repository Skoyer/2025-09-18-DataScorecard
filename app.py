import os
from flask import Flask, request, render_template, redirect, url_for, flash, send_file, session, jsonify
from werkzeug.utils import secure_filename
from controllers.analyzer import DataAnalyzer
import yaml
from dotenv import load_dotenv
from models.scoring import DataQualityRecommender
from lxml import etree
import re

# Load environment variables from a .env file if present
load_dotenv()

app = Flask(__name__, template_folder="views/templates", static_folder="static")
# Prefer FLASK_SECRET_KEY, then SECRET_KEY; fall back to a random key if none provided
_app_secret = os.getenv('FLASK_SECRET_KEY') or os.getenv('SECRET_KEY') or os.urandom(24)
app.secret_key = _app_secret
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('outputs', exist_ok=True)

ALLOWED_DATA_EXTENSIONS = {'csv', 'xlsx', 'xls'}
ALLOWED_XML_EXTENSIONS = {'xml'}

def get_llm_provider():
    """Get the current LLM provider from the session, default to config."""
    return session.get('llm_provider', get_default_llm_provider())

def get_ollama_model():
    """Get the current Ollama model from the session, default to config."""
    return session.get('ollama_model', get_default_ollama_model())

def get_default_llm_provider():
    """Read the default LLM provider from the config file."""
    try:
        with open('config.yml', 'r') as f:
            config = yaml.safe_load(f)
            return config.get('llm_config', {}).get('provider', 'openai')
    except FileNotFoundError:
        return 'openai'

def get_default_ollama_model():
    """Read the default Ollama model from the config file."""
    try:
        with open('config.yml', 'r') as f:
            config = yaml.safe_load(f)
            return config.get('llm_config', {}).get('ollama_model', 'llama3.1:8b')
    except FileNotFoundError:
        return 'llama3.1:8b'

def get_default_ollama_model():
    """Read the default Ollama model from the config file."""
    try:
        with open('config.yml', 'r') as f:
            config = yaml.safe_load(f)
            return config.get('llm_config', {}).get('ollama_model', 'llama3.1:8b')
    except FileNotFoundError:
        return 'llama3.1:8b'

def set_llm_provider(provider):
    """Set the LLM provider in the session."""
    session['llm_provider'] = provider

def set_ollama_model(model):
    """Set the Ollama model in the session."""
    session['ollama_model'] = model

def allowed_data_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_DATA_EXTENSIONS

def allowed_xml_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_XML_EXTENSIONS

@app.context_processor
def inject_llm_provider():
    """Inject the current LLM provider and Ollama model into all templates."""
    return dict(
        llm_provider=get_llm_provider(),
        ollama_model=get_ollama_model()
    )

@app.route('/')
def home():
    return render_template('upload.html')

@app.route('/health')
def health():
    """Simple health check endpoint.
    Returns JSON with overall status and any basic startup errors found.
    """
    try:
        ok = True
        errors = []

        # Basic filesystem checks used by the app
        upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
        if not os.path.isdir(upload_folder):
            errors.append(f'upload_folder_missing: {upload_folder}')
            ok = False
        if not os.path.isdir('outputs'):
            errors.append('outputs_folder_missing: outputs')
            ok = False

        status = 'ok' if ok else 'fail'
        return jsonify({'status': status, 'errors': errors}), (200 if ok else 500)
    except Exception as e:
        return jsonify({'status': 'fail', 'errors': [str(e)]}), 500

@app.route('/upload', methods=['POST'])
def upload_file():
    # Check for data file
    if 'data_file' not in request.files:
        flash('No data file selected')
        return redirect(request.url)

    data_file = request.files['data_file']
    if data_file.filename == '':
        flash('No data file selected')
        return redirect(request.url)

    # Check for optional XML file
    xml_file = request.files.get('xml_file')
    xml_filepath = None

    if xml_file and xml_file.filename != '' and allowed_xml_file(xml_file.filename):
        xml_filename = secure_filename(xml_file.filename)
        xml_filepath = os.path.join(app.config['UPLOAD_FOLDER'], xml_filename)
        xml_file.save(xml_filepath)
    elif xml_file and xml_file.filename != '':
        flash('Invalid XML file type. Please upload XML files only.')
        return redirect(url_for('home'))

    # Process data file
    if data_file and allowed_data_file(data_file.filename):
        data_filename = secure_filename(data_file.filename)
        data_filepath = os.path.join(app.config['UPLOAD_FOLDER'], data_filename)
        data_file.save(data_filepath)

        try:
            analyzer = DataAnalyzer(
                llm_provider=get_llm_provider(),
                ollama_model=get_ollama_model()
            )
            results = analyzer.analyze_dataset(data_filepath, data_filename, xml_filepath)

            # Ensure results is a dict
            if not isinstance(results, dict):
                # Make a minimal dict so template rendering won't fail
                results = {
                    'overall_score': 'N/A',
                    'xml_file': None,
                    'output_dir': '',
                    'profile_results': {},
                    'basic_info': {}
                }

            # Extract dataset_name and timestamp for url_for (defensive accessors)
            results['dataset_name'] = os.path.basename(os.path.dirname(results.get('output_dir', '')))
            results['timestamp'] = os.path.basename(results.get('output_dir', ''))

            # Ensure a UI-friendly summary is present (fallback if analyzer didn't include it)
            if 'summary' not in results or not isinstance(results.get('summary'), dict):
                try:
                    profile_results = results.get('profile_results', {})
                    basic_info = results.get('basic_info', {})
                    cols = profile_results.get('columns', {}) if isinstance(profile_results, dict) else {}

                    critical_set = set()
                    relevant_set = set()
                    for col_name, col_info in cols.items():
                        name_l = col_name.lower()
                        uniq = float(col_info.get('uniqueness', 0))
                        comp = float(col_info.get('completeness', 0))
                        category = col_info.get('category', '').lower() if col_info.get('category') else ''

                        if 'id' in name_l or name_l.endswith('_id'):
                            critical_set.add(col_name)
                        elif uniq > 0.95:
                            critical_set.add(col_name)
                        elif comp < 0.8:
                            critical_set.add(col_name)

                        if category == 'numeric' and comp > 0.9:
                            relevant_set.add(col_name)
                        elif 'date' in name_l or 'time' in name_l:
                            relevant_set.add(col_name)
                        elif category == 'categorical' and 0.1 < uniq < 0.8:
                            relevant_set.add(col_name)

                    total_columns = basic_info.get('total_columns', len(cols))
                    nonessential_count = total_columns - len(critical_set | relevant_set)
                    if nonessential_count < 0:
                        nonessential_count = 0
                    results['summary'] = {
                        'critical_count': len(critical_set),
                        'relevant_count': len(relevant_set),
                        'nonessential_count': nonessential_count
                    }
                except Exception:
                    results['summary'] = {'critical_count': 0, 'relevant_count': 0, 'nonessential_count': 0}

            flash(f'Successfully analyzed {data_filename}')
            return render_template('report.html', filename=data_filename,
                                   results=results, xml_file=results['xml_file'],
                                   output_dir=results['output_dir'])
        except Exception as e:
            flash(f'Error processing file: {str(e)}')
            return redirect(url_for('home'))
    else:
        flash('Invalid data file type. Please upload CSV or Excel files only.')
        return redirect(url_for('home'))

@app.route('/download/<dataset_name>/<timestamp>/<filename>')
def download_file(dataset_name, timestamp, filename):
    path = os.path.join('outputs', dataset_name, timestamp, filename)
    return send_file(path, as_attachment=True)

@app.route('/rules')
def show_rules():
    from models.custom_rules import CustomRulesManager
    rules_manager = CustomRulesManager()
    documentation = rules_manager.get_available_rules_documentation()
    return render_template('rules.html', documentation=documentation)

@app.route('/llm_status')
def llm_status():
    """Check LLM connection status and available models."""
    try:
        current_provider = get_llm_provider()
        current_ollama_model = get_ollama_model()
        llm_client = None
        config_info = {}

        try:
            from services.llm_client import LLMClient
            llm_client = LLMClient(
                provider_override=current_provider,
                ollama_model_override=current_ollama_model
            )
            config_info = llm_client.get_config()
        except Exception as config_error:
            return render_template('llm_status.html',
                                 provider=current_provider,
                                 connection_status="Configuration Error",
                                 error_message=f"Failed to load LLM client: {str(config_error)}",
                                 available_models=[],
                                 config_info={})

        # Test connection
        connection_status = "Connected"
        error_message = None
        available_models = []

        try:
            llm_client.test_connection()

            # If it's Ollama (FastAPI), try to get available models
            if current_provider == 'ollama':
                client = llm_client.get_client()
                if hasattr(client, 'get_available_models'):
                    available_models = client.get_available_models()

        except Exception as e:
            connection_status = "Failed"
            error_message = str(e)

        return render_template('llm_status.html',
                             provider=current_provider,
                             connection_status=connection_status,
                             error_message=error_message,
                             available_models=available_models,
                             config_info=config_info,
                             current_ollama_model=current_ollama_model)

    except Exception as e:
        return render_template('llm_status.html',
                             provider=get_llm_provider(),
                             connection_status="Error",
                             error_message=str(e),
                             available_models=[],
                             config_info={},
                             current_ollama_model=get_ollama_model())

@app.route('/switch_llm', methods=['POST'])
def switch_llm():
    current_provider = get_llm_provider()
    new_provider = 'ollama' if current_provider == 'openai' else 'openai'
    set_llm_provider(new_provider)
    flash(f'Switched LLM provider to {new_provider.upper()}')
    return redirect(request.referrer or url_for('home'))

@app.route('/switch_ollama_model', methods=['POST'])
def switch_ollama_model():
    """Switch the active Ollama model."""
    model_name = request.form.get('model_name')
    if model_name:
        set_ollama_model(model_name)
        flash(f'Switched Ollama model to {model_name}')
    else:
        flash('No model selected', 'error')
    return redirect(url_for('llm_status'))

@app.route('/reset_llm_config', methods=['POST'])
def reset_llm_config():
    """Reset LLM configuration to use config file defaults."""
    # Clear session overrides
    session.pop('llm_provider', None)
    session.pop('ollama_model', None)

    # Get the current config file values
    config_provider = get_default_llm_provider()
    config_model = get_default_ollama_model()

    flash(f'Reset to config file defaults: {config_provider.upper()}' +
          (f' ({config_model})' if config_provider == 'ollama' else ''))
    return redirect(request.referrer or url_for('home'))

@app.route('/configure_quality', methods=['GET', 'POST'])
def configure_quality():
    """Configuration wizard for data quality scoring"""
    if request.method == 'GET':
        return render_template('configure_quality.html')

    # Handle configuration form submission
    # Capture basic lists
    critical_columns = request.form.getlist('critical_columns')
    unique_columns = request.form.getlist('unique_columns')

    # Capture per-column metadata arrays
    meta_col_names = request.form.getlist('metadata_column_name[]')
    meta_data_types = request.form.getlist('metadata_data_type[]')
    meta_rules = request.form.getlist('metadata_validation_rule[]')

    # Build column_metadata from parallel arrays
    column_metadata = {}
    for idx, col in enumerate(meta_col_names):
        col = col.strip()
        if not col:
            continue
        data_type = meta_data_types[idx] if idx < len(meta_data_types) else ''
        rule_text = meta_rules[idx] if idx < len(meta_rules) else ''
        # Attempt to parse rule_text if it's JSON-like, else store as string under 'domain_rules'
        try:
            import json as _json
            parsed = _json.loads(rule_text) if rule_text else None
        except Exception:
            parsed = None
        column_metadata[col] = {
            'datatype': data_type,
            'domain_rules': parsed or rule_text,
            # Placeholder for future fields surfaced in UI
            'business_definition': ''
        }

    config_data = {
        'critical_columns': [c for c in critical_columns if c.strip()],
        'unique_columns': [c for c in unique_columns if c.strip()],
        'column_metadata': column_metadata,
        'business_rules': {},
        'consistency_rules': [],
        'conformity_rules': {}
    }

    # Store configuration in session for use in analysis
    session['quality_config'] = config_data
    flash('Quality configuration saved successfully!', 'success')
    return redirect(url_for('upload_file'))

@app.route('/analyze_xml/<dataset_name>/<timestamp>/analysis.xml')
def analyze_xml(dataset_name, timestamp):
    """Display and analyze existing XML analysis file"""
    xml_path = os.path.join('outputs', dataset_name, timestamp, 'analysis.xml')

    if not os.path.exists(xml_path):
        flash('XML file not found', 'error')
        return redirect(url_for('upload_file'))

    # Parse XML file
    try:
        tree = etree.parse(xml_path)
        root = tree.getroot()

        # Extract analysis data
        analysis_data = {
            'dataset_name': root.get('dataset_name', 'Unknown'),
            'analysis_date': root.get('analysis_date', 'Unknown'),
            'overall_score': root.get('overall_score', '0'),
            'columns': []
        }

        # Parse column information - avoid duplicates by using a dict
        columns_dict = {}
        for col_elem in root.xpath('.//column[@name]'):
            col_name = col_elem.get('name')
            if col_name not in columns_dict:
                col_data = {
                    'name': col_name,
                    'completeness': col_elem.get('completeness', '0'),
                    'uniqueness': col_elem.get('uniqueness', '0'),
                    'data_type': col_elem.get('data_type', 'unknown'),
                    'category': col_elem.get('category', 'unknown'),
                    'rules': []
                }

                # Extract existing rules
                for rule_elem in col_elem.xpath('.//rule'):
                    rule_data = {
                        'type': rule_elem.get('type'),
                        'description': rule_elem.text or '',
                        'penalty': rule_elem.get('penalty', '0')
                    }
                    col_data['rules'].append(rule_data)

                columns_dict[col_name] = col_data

        analysis_data['columns'] = list(columns_dict.values())

        # Parse existing categorization from XML instead of creating our own
        recommendations = {
            'critical': [],
            'important': [],
            'non_essential': [],
            'reasoning': {}
        }

        # Extract critical columns from XML
        for critical_elem in root.xpath('.//critical_columns/column'):
            col_name = critical_elem.get('name')
            reason = critical_elem.get('reason', 'Critical column')
            if col_name and col_name not in recommendations['critical']:
                recommendations['critical'].append(col_name)
                recommendations['reasoning'][col_name] = [reason]

        # Extract relevant/important columns from XML
        for relevant_elem in root.xpath('.//relevant_columns/column'):
            col_name = relevant_elem.get('name')
            importance = relevant_elem.get('importance', 'Important column')
            if col_name and col_name not in recommendations['important']:
                recommendations['important'].append(col_name)
                recommendations['reasoning'][col_name] = [importance]

        # For columns not explicitly categorized, use fallback logic
        categorized_columns = set(recommendations['critical'] + recommendations['important'])
        for col in analysis_data['columns']:
            col_name = col['name']
            if col_name not in categorized_columns:
                completeness = float(col.get('completeness', 0))
                uniqueness = float(col.get('uniqueness', 0))

                if completeness < 0.5:
                    recommendations['non_essential'].append(col_name)
                    recommendations['reasoning'][col_name] = ['Low completeness suggests optional field']
                else:
                    recommendations['important'].append(col_name)
                    recommendations['reasoning'][col_name] = ['Standard business field']

        return render_template('analyze_xml.html',
                             analysis_data=analysis_data,
                             recommendations=recommendations,
                             dataset_name=dataset_name,
                             timestamp=timestamp)

    except Exception as e:
        flash(f'Error parsing XML file: {str(e)}', 'error')
        return redirect(url_for('upload_file'))

@app.route('/api/recommend_rules', methods=['POST'])
def recommend_rules():
    """API endpoint to get rule recommendations for a column"""
    data = request.get_json()
    column_name = data.get('column_name')
    column_type = data.get('column_type', 'string')
    sample_values = data.get('sample_values', [])
    recommender = DataQualityRecommender()

    # Generate recommendations based on column type and sample values
    recommendations = []

    if column_type == 'string':
        # Check for common patterns
        for pattern_name, pattern in recommender.common_patterns.items():
            if any(re.match(pattern, str(val)) for val in sample_values[:10]):
                recommendations.append({
                    'type': 'pattern',
                    'name': f'{pattern_name.title()} Validation',
                    'rule': {'pattern': pattern},
                    'description': f'Validates {pattern_name} format'
                })

        # Check for categorical data
        unique_values = list(set(sample_values))
        if len(unique_values) <= 10:
            for domain_name, domain_values in recommender.common_domains.items():
                overlap = len(set(unique_values) & set(domain_values))
                if overlap / len(unique_values) > 0.7:
                    recommendations.append({
                        'type': 'domain',
                        'name': f'{domain_name.title()} Domain',
                        'rule': {'domain': domain_values},
                        'description': f'Validates against {domain_name} categories'
                    })

    elif column_type in ['numeric', 'integer']:
        # Suggest range validation
        numeric_values = [float(v) for v in sample_values if str(v).replace('.', '').isdigit()]
        if numeric_values:
            min_val, max_val = min(numeric_values), max(numeric_values)
            recommendations.append({
                'type': 'range',
                'name': 'Numeric Range Validation',
                'rule': {'min_value': min_val, 'max_value': max_val},
                'description': f'Validates values between {min_val} and {max_val}'
            })

    return jsonify({'recommendations': recommendations})

@app.route('/api/add_rule', methods=['POST'])
def add_rule():
    """API endpoint to add a rule to a column in XML"""
    data = request.get_json()
    xml_filename = data.get('xml_filename')
    column_name = data.get('column_name')
    rule_data = data.get('rule_data')

    xml_path = os.path.join('outputs', xml_filename)

    try:
        # Parse existing XML
        tree = etree.parse(xml_path)
        root = tree.getroot()

        # Find the column element
        col_elem = root.xpath(f'.//column[@name="{column_name}"]')[0]

        # Add new rule element
        rule_elem = etree.SubElement(col_elem, 'rule')
        rule_elem.set('type', rule_data['type'])
        rule_elem.set('penalty', str(rule_data.get('penalty', 10)))
        rule_elem.text = rule_data.get('description', '')

        # Add rule-specific attributes
        if 'pattern' in rule_data:
            rule_elem.set('pattern', rule_data['pattern'])
        if 'domain' in rule_data:
            rule_elem.set('domain', ','.join(rule_data['domain']))
        if 'min_value' in rule_data:
            rule_elem.set('min_value', str(rule_data['min_value']))
        if 'max_value' in rule_data:
            rule_elem.set('max_value', str(rule_data['max_value']))

        # Save updated XML
        tree.write(xml_path, pretty_print=True, xml_declaration=True, encoding='utf-8')

        return jsonify({'success': True, 'message': 'Rule added successfully'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/update_column_category/<dataset_name>/<timestamp>', methods=['POST'])
def update_column_category(dataset_name, timestamp):
    """API endpoint to update column category (critical/important/non-essential)"""
    data = request.get_json()
    column_name = data.get('column_name')
    new_category = data.get('category')

    xml_path = os.path.join('outputs', dataset_name, timestamp, 'analysis.xml')

    try:
        tree = etree.parse(xml_path)
        root = tree.getroot()

        # Find and update column category
        col_elem = root.xpath(f'.//column[@name="{column_name}"]')[0]
        col_elem.set('category', new_category)

        # Save updated XML
        tree.write(xml_path, pretty_print=True, xml_declaration=True, encoding='utf-8')

        return jsonify({'success': True, 'message': 'Column category updated'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True)