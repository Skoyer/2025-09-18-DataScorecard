
# Add these routes to your app.py file

from models.scoring import InvertedDataQualityScorer, DataQualityRecommender
from lxml import etree
import json

@app.route('/configure_quality', methods=['GET', 'POST'])
def configure_quality():
    """Configuration wizard for data quality scoring"""
    if request.method == 'GET':
        return render_template('configure_quality.html')

    # Handle configuration form submission
    config_data = {
        'critical_columns': request.form.getlist('critical_columns'),
        'unique_columns': request.form.getlist('unique_columns'),
        'column_metadata': {},
        'business_rules': {},
        'consistency_rules': [],
        'conformity_rules': {}
    }

    # Store configuration in session for use in analysis
    session['quality_config'] = config_data
    flash('Quality configuration saved successfully!', 'success')
    return redirect(url_for('upload_file'))

@app.route('/analyze_xml/<filename>')
def analyze_xml(filename):
    """Display and analyze existing XML analysis file"""
    xml_path = os.path.join('outputs', filename)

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

        # Parse column information
        for col_elem in root.xpath('.//column'):
            col_data = {
                'name': col_elem.get('name'),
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

            analysis_data['columns'].append(col_data)

        # Initialize recommender for suggestions
        recommender = DataQualityRecommender()

        # Mock DataFrame for recommendations (in real implementation, load original data)
        # For now, we'll use the XML data to make basic recommendations
        recommendations = {
            'critical': [],
            'important': [],
            'non_essential': [],
            'reasoning': {}
        }

        for col in analysis_data['columns']:
            completeness = float(col['completeness'])
            uniqueness = float(col['uniqueness'])

            if uniqueness > 0.95:
                recommendations['critical'].append(col['name'])
                recommendations['reasoning'][col['name']] = ['High uniqueness suggests key column']
            elif completeness > 0.9 and uniqueness > 0.1:
                recommendations['important'].append(col['name'])
                recommendations['reasoning'][col['name']] = ['High completeness with good diversity']
            elif completeness < 0.5:
                recommendations['non_essential'].append(col['name'])
                recommendations['reasoning'][col['name']] = ['Low completeness suggests optional field']
            else:
                recommendations['important'].append(col['name'])
                recommendations['reasoning'][col['name']] = ['Standard business field']

        return render_template('analyze_xml.html', 
                             analysis_data=analysis_data,
                             recommendations=recommendations)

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
    dataset_name = data.get('dataset_name')
    timestamp = data.get('timestamp')
    column_name = data.get('column_name')
    rule_data = data.get('rule_data')

    if not all([dataset_name, timestamp, column_name, rule_data]):
        return jsonify({'success': False, 'error': 'Missing required data'}), 400

    xml_path = os.path.join('outputs', dataset_name, timestamp, 'analysis.xml')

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

@app.route('/api/update_column_category', methods=['POST'])
def update_column_category():
    """API endpoint to update column category (critical/important/non-essential)"""
    data = request.get_json()
    dataset_name = data.get('dataset_name')
    timestamp = data.get('timestamp')
    column_name = data.get('column_name')
    new_category = data.get('category')

    if not all([dataset_name, timestamp, column_name, new_category]):
        return jsonify({'success': False, 'error': 'Missing required data'}), 400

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