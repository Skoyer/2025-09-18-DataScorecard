from lxml import etree
from typing import Dict, List, Any, Optional
import os

class CustomRulesManager:
    """
    Manages custom validation rules that can be applied to data quality analysis.
    """
    
    def __init__(self):
        self.available_rule_types = {
            'min_completeness': {
                'description': 'Minimum required completeness percentage for a column',
                'parameters': ['threshold', 'penalty'],
                'example': {'type': 'min_completeness', 'column': 'email', 'threshold': 0.95, 'penalty': 15}
            },
            'min_uniqueness': {
                'description': 'Minimum required uniqueness percentage for a column',
                'parameters': ['threshold', 'penalty'],
                'example': {'type': 'min_uniqueness', 'column': 'user_id', 'threshold': 0.99, 'penalty': 20}
            },
            'required_column': {
                'description': 'Column must be present in the dataset',
                'parameters': ['penalty'],
                'example': {'type': 'required_column', 'column': 'id', 'penalty': 25}
            },
            'max_null_count': {
                'description': 'Maximum allowed null values in a column',
                'parameters': ['max_nulls', 'penalty'],
                'example': {'type': 'max_null_count', 'column': 'name', 'max_nulls': 5, 'penalty': 10}
            },
            'data_type_validation': {
                'description': 'Validate that column contains expected data type',
                'parameters': ['expected_type', 'penalty'],
                'example': {'type': 'data_type_validation', 'column': 'age', 'expected_type': 'numeric', 'penalty': 15}
            },
            'range_validation': {
                'description': 'Validate that numeric values fall within expected range',
                'parameters': ['min_value', 'max_value', 'penalty'],
                'example': {'type': 'range_validation', 'column': 'age', 'min_value': 0, 'max_value': 120, 'penalty': 10}
            },
            'pattern_validation': {
                'description': 'Validate that text values match a specific pattern (regex)',
                'parameters': ['pattern', 'penalty'],
                'example': {'type': 'pattern_validation', 'column': 'email', 'pattern': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', 'penalty': 20}
            }
        }
    
    def parse_rules_from_xml(self, xml_path: str) -> List[Dict]:
        """
        Parse custom validation rules from an existing analysis XML file.
        """
        if not os.path.exists(xml_path):
            return []
        
        try:
            tree = etree.parse(xml_path)
            root = tree.getroot()
            
            rules = []
            
            # Look for custom_rules section
            custom_rules_section = root.find('.//custom_rules')
            if custom_rules_section is not None:
                for rule_elem in custom_rules_section.findall('rule'):
                    rule = {
                        'type': rule_elem.get('type'),
                        'column': rule_elem.get('column'),
                    }
                    
                    # Parse parameters
                    for param_elem in rule_elem.findall('parameter'):
                        param_name = param_elem.get('name')
                        param_value = param_elem.text
                        
                        # Try to convert to appropriate type
                        try:
                            if '.' in param_value:
                                rule[param_name] = float(param_value)
                            else:
                                rule[param_name] = int(param_value)
                        except ValueError:
                            rule[param_name] = param_value
                    
                    rules.append(rule)
            
            return rules
            
        except Exception as e:
            print(f"Error parsing XML rules: {e}")
            return []
    
    def add_rules_to_xml(self, root_element, custom_rules: List[Dict]):
        """
        Add custom rules section to XML output.
        """
        if not custom_rules:
            return
        
        custom_rules_elem = etree.SubElement(root_element, "custom_rules")
        
        for rule in custom_rules:
            rule_elem = etree.SubElement(custom_rules_elem, "rule")
            rule_elem.set("type", rule.get('type', ''))
            rule_elem.set("column", rule.get('column', ''))
            
            # Add parameters as child elements
            for key, value in rule.items():
                if key not in ['type', 'column']:
                    param_elem = etree.SubElement(rule_elem, "parameter")
                    param_elem.set("name", key)
                    param_elem.text = str(value)
    
    def validate_rule(self, rule: Dict) -> tuple[bool, str]:
        """
        Validate that a custom rule is properly formatted.
        """
        if 'type' not in rule:
            return False, "Rule must have a 'type' field"
        
        rule_type = rule['type']
        if rule_type not in self.available_rule_types:
            return False, f"Unknown rule type: {rule_type}"
        
        if 'column' not in rule:
            return False, "Rule must have a 'column' field"
        
        # Check required parameters
        rule_def = self.available_rule_types[rule_type]
        required_params = rule_def['parameters']
        
        for param in required_params:
            if param not in rule:
                return False, f"Rule type '{rule_type}' requires parameter: {param}"
        
        return True, "Rule is valid"
    
    def get_available_rules_documentation(self) -> str:
        """
        Generate documentation for available custom rules.
        """
        doc = []
        doc.append("CUSTOM VALIDATION RULES DOCUMENTATION")
        doc.append("=" * 50)
        doc.append("")
        doc.append("Available rule types and their usage:")
        doc.append("")
        
        for rule_type, rule_info in self.available_rule_types.items():
            doc.append(f"{rule_type.upper()}:")
            doc.append(f"  Description: {rule_info['description']}")
            doc.append(f"  Parameters: {', '.join(rule_info['parameters'])}")
            doc.append(f"  Example: {rule_info['example']}")
            doc.append("")
        
        doc.append("HOW TO ADD CUSTOM RULES TO XML:")
        doc.append("-" * 30)
        doc.append("1. Open your analysis.xml file")
        doc.append("2. Add a <custom_rules> section after the <dataset> section")
        doc.append("3. Add individual <rule> elements with appropriate attributes and parameters")
        doc.append("")
        doc.append("Example XML structure:")
        doc.append("""
<analysis guid="..." analysis_time="..." overall_score="...">
  <dataset name="...">
    <!-- column data -->
  </dataset>
  <custom_rules>
    <rule type="min_completeness" column="email">
      <parameter name="threshold">0.95</parameter>
      <parameter name="penalty">15</parameter>
    </rule>
    <rule type="required_column" column="id">
      <parameter name="penalty">25</parameter>
    </rule>
  </custom_rules>
</analysis>
        """)
        
        return "\n".join(doc)