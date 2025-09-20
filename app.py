import os
import pandas as pd
from flask import Flask, request, render_template, redirect, url_for, flash, send_file, session
from werkzeug.utils import secure_filename
from datetime import datetime
from models.data_ingest import DataIngestor
from models.profiler import DataProfiler
from controllers.analyzer import DataAnalyzer
import yaml
from dotenv import load_dotenv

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

@app.route('/download/<path:output_dir>/<filename>')
def download_file(output_dir, filename):
    path = os.path.join(output_dir, filename)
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

if __name__ == '__main__':
    app.run(debug=True)