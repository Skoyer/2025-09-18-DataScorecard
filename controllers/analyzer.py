from datetime import datetime
from lxml import etree
from models.data_ingest import DataIngestor
from models.profiler import DataProfiler
from models.scoring import InvertedDataQualityScorer
from models.custom_rules import CustomRulesManager
import os
import uuid
from services.llm_client import LLMClient
from flask import session
import pytz
class DataAnalyzer:
    def __init__(self, llm_provider=None, ollama_model=None):
        self.ingestor = DataIngestor()
        self.profiler = DataProfiler()
        self.llm_client = LLMClient(
            provider_override=llm_provider,
            ollama_model_override=ollama_model
        )
        self.scorer = InvertedDataQualityScorer()
        self.rules_manager = CustomRulesManager()

    def analyze_dataset(self, filepath, filename, xml_filepath=None):
        df = self.ingestor.load_dataset(filepath)
        basic_info = self.ingestor.get_basic_info(df)
        profile_results = self.profiler.profile_dataset(df)

        # Parse custom rules from XML if provided and extract configuration
        custom_rules = []
        xml_config = {}
        
        if xml_filepath:
            custom_rules = self.rules_manager.parse_rules_from_xml(xml_filepath)
            xml_config = self._extract_config_from_xml(xml_filepath)

        # ✅ FIX: Build user configuration from XML, session, or defaults
        try:
            session_config = session.get('quality_config', {})
        except Exception:
            session_config = {}

        # Merge XML config with session config (XML takes precedence)
        user_config = {
            'critical_columns': xml_config.get('critical_columns', session_config.get('critical_columns', [])),
            'unique_columns': xml_config.get('unique_columns', session_config.get('unique_columns', [])),
            'column_metadata': xml_config.get('column_metadata', session_config.get('column_metadata', {})),
            'business_rules': xml_config.get('business_rules', session_config.get('business_rules', {})),
            'consistency_rules': xml_config.get('consistency_rules', session_config.get('consistency_rules', [])),
            'conformity_rules': xml_config.get('conformity_rules', session_config.get('conformity_rules', {}))
        }

        # Calculate detailed scores using inverted framework
        scoring_results = self.scorer.calculate_inverted_score(df, user_config, custom_rules)

        # Check if there was any configuration to base the score on
        has_config = (
            bool(custom_rules) or
            bool(user_config.get('critical_columns')) or
            bool(user_config.get('unique_columns')) or
            bool(user_config.get('business_rules')) or
            bool(user_config.get('consistency_rules')) or
            bool(user_config.get('conformity_rules'))
        )

        if has_config:
            overall_score = scoring_results['overall_score']
        else:
            overall_score = "N/A"
            scoring_results['overall_score'] = "N/A"

        # Generate unique GUID and timestamp
        guid = str(uuid.uuid4())
        analysis_time = datetime.now().isoformat()

        # ✅ FIX: Create output directory following the existing pattern
        # Extract dataset name without extension for folder naming
        dataset_name = os.path.splitext(filename)[0]
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

        # Create directory structure: outputs/dataset_name/timestamp/
        output_dir = os.path.join("outputs", dataset_name, timestamp)
        os.makedirs(output_dir, exist_ok=True)

        # Configuration extraction moved to a class-level method to improve testability and reuse.
        # Previously the _extract_config_from_xml helper was defined here as a nested function.
        # It has been moved to its own method: def _extract_config_from_xml(self, xml_filepath)

        # Generate enhanced XML output
        xml_path = self._generate_enhanced_xml_output(
            profile_results, filename, guid, analysis_time, 
            overall_score, output_dir, custom_rules, df, user_config
        )

        # Generate summary and scoring files
        summary_path = self._generate_summary_output(
            basic_info, profile_results, filename, guid, 
            analysis_time, overall_score, output_dir
        )

        scoring_path = self._generate_scoring_output(
            scoring_results, filename, guid, analysis_time,
            overall_score, output_dir
        )

        # Build a short summary for the UI (counts of critical/relevant/non-essential columns)
        try:
            critical_cols = self._identify_critical_columns(df, profile_results)
            relevant_cols = self._identify_relevant_columns(df, profile_results)
            critical_set = set(critical_cols.keys()) if isinstance(critical_cols, dict) else set(critical_cols)
            relevant_set = set(relevant_cols.keys()) if isinstance(relevant_cols, dict) else set(relevant_cols)
            total_columns = basic_info.get('total_columns', len(profile_results.get('columns', {})))
            nonessential_count = total_columns - len(critical_set | relevant_set)
            if nonessential_count < 0:
                nonessential_count = 0
            summary = {
                'critical_count': len(critical_set),
                'relevant_count': len(relevant_set),
                'nonessential_count': nonessential_count
            }
        except Exception:
            summary = {'critical_count': 0, 'relevant_count': 0, 'nonessential_count': 0}

        return {
            'guid': guid,
            'analysis_time': analysis_time,
            'overall_score': overall_score,
            'xml_file': xml_path,              # ✅ Changed from xml_path
            'summary_file': summary_path,      # ✅ Changed from summary_path
            'scoring_file': scoring_path,      # ✅ Changed from scoring_path
            'output_dir': output_dir,
            'basic_info': basic_info,
            'profile_results': profile_results,
            'scoring_results': scoring_results,
            'summary': summary
        }

    def _extract_config_from_xml(self, xml_filepath):
        """Extract configuration from an XML file and return it as a dictionary.

        This was previously defined as a nested helper inside analyze_dataset. It
        has been moved to a class-level method so other methods/tests can call it.
        """
        config = {
            'critical_columns': [],
            'unique_columns': [],
            'column_metadata': {},
            'business_rules': {},
            'consistency_rules': [],
            'conformity_rules': {}
        }

        try:
            tree = etree.parse(xml_filepath)
            root = tree.getroot()

            # Extract critical columns
            critical_cols = root.xpath('.//critical_columns/column')
            for col in critical_cols:
                col_name = col.get('name')
                if col_name:
                    config['critical_columns'].append(col_name)

            # Extract quality rules and convert to configuration
            quality_rules = root.xpath('.//quality_rules/rule')
            for rule in quality_rules:
                rule_type = rule.get('type')
                column = rule.get('column')
                severity = rule.get('severity', 'warning')

                if rule_type == 'uniqueness' and column:
                    config['unique_columns'].append(column)
                elif rule_type == 'business_rule' and column:
                    condition = rule.find('condition')
                    if condition is not None and condition.text:
                        if column not in config['business_rules']:
                            config['business_rules'][column] = []
                        config['business_rules'][column].append({
                            'condition': condition.text,
                            'severity': severity
                        })

            # Extract column metadata
            columns = root.xpath('.//dataset/column')
            for col in columns:
                col_name = col.get('name')
                if col_name:
                    config['column_metadata'][col_name] = {
                        'completeness': float(col.get('completeness', 0)),
                        'uniqueness': float(col.get('uniqueness', 0)),
                        'data_type': col.get('data_type', 'unknown'),
                        'category': col.get('category', 'unknown')
                    }

        except Exception as e:
            print(f"Warning: Could not extract config from XML: {e}")

        return config

    def _generate_enhanced_xml_output(self, profile_results, original_filename, guid, analysis_time,
                                    overall_score, output_dir, custom_rules=None, df=None, user_config=None):
        """Generate enhanced XML output with AI recommendations and detailed analysis"""

        # Create timezone-aware timestamp
        ny_tz = pytz.timezone('America/New_York')
        utc_tz = pytz.UTC

        # Parse the analysis time and convert to timezone-aware
        dt = datetime.fromisoformat(analysis_time.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = utc_tz.localize(dt)

        ny_time = dt.astimezone(ny_tz)
        utc_time = dt.astimezone(utc_tz)

        root = etree.Element("analysis")
        root.set("guid", guid)
        root.set("analysis_time", ny_time.isoformat())
        root.set("analysis_time_utc", utc_time.isoformat())
        root.set("timezone", "America/New_York")
        root.set("overall_score", str(overall_score))
        root.set("dataset_name", original_filename)

        # Add LLM provider information
        llm_info = etree.SubElement(root, "llm_info")
        llm_info.set("provider", self.llm_client.provider)
        llm_info.set("model", getattr(self.llm_client, 'model', 'unknown'))

        # Enhanced dataset analysis
        dataset = etree.SubElement(root, "dataset", name=original_filename)

        # Identify critical and relevant columns based on data analysis
        critical_columns = self._identify_critical_columns(df, profile_results)
        relevant_columns = self._identify_relevant_columns(df, profile_results)

        # Add critical columns section
        if critical_columns:
            critical_section = etree.SubElement(dataset, "critical_columns")
            for col_name, reason in critical_columns.items():
                col_elem = etree.SubElement(critical_section, "column", name=col_name)
                col_elem.set("reason", reason)

        # Add relevant columns section
        if relevant_columns:
            relevant_section = etree.SubElement(dataset, "relevant_columns")
            for col_name, importance in relevant_columns.items():
                col_elem = etree.SubElement(relevant_section, "column", name=col_name)
                # ensure importance is stored as a string
                col_elem.set("importance", str(importance))

        # Enhanced column analysis
        for colname, col in profile_results['columns'].items():
            c = etree.SubElement(dataset, "column", name=colname)

            # Safely get completeness/uniqueness with defaults
            completeness = col.get('completeness', 0)
            uniqueness = col.get('uniqueness', 0)
            c.set("completeness", str(completeness))
            c.set("uniqueness", str(uniqueness))

            # Normalize data_type: if it's a dict try common keys, otherwise use string form
            dt = col.get('data_type', 'unknown')
            if isinstance(dt, dict):
                dt_val = dt.get('type') or dt.get('name') or str(dt)
            else:
                dt_val = str(dt)
            c.set("data_type", dt_val)

            c.set("category", col.get('category', 'unknown'))

            # Add quality assessment
            quality_issues = self._assess_column_quality(df[colname] if df is not None else None, col)
            if quality_issues:
                issues_elem = etree.SubElement(c, "quality_issues")
                for issue in quality_issues:
                    issue_elem = etree.SubElement(issues_elem, "issue")
                    issue_elem.set("type", issue['type'])
                    issue_elem.set("severity", issue['severity'])
                    issue_elem.text = issue['description']

        # AI Recommendations section
        ai_recommendations = etree.SubElement(root, "ai_recommendations")
        recommendations = self._generate_ai_recommendations(df, profile_results, critical_columns, relevant_columns)

        for rec in recommendations:
            rec_elem = etree.SubElement(ai_recommendations, "recommendation")
            rec_elem.set("priority", rec['priority'])
            rec_elem.set("category", rec['category'])
            rec_elem.set("impact", rec['impact'])

            title_elem = etree.SubElement(rec_elem, "title")
            title_elem.text = rec['title']

            desc_elem = etree.SubElement(rec_elem, "description")
            desc_elem.text = rec['description']

            if 'implementation' in rec:
                impl_elem = etree.SubElement(rec_elem, "implementation")
                impl_elem.text = rec['implementation']

        # Quality rules section with enhanced rules
        quality_rules = etree.SubElement(root, "quality_rules")
        enhanced_rules = self._generate_enhanced_quality_rules(df, profile_results)

        for rule in enhanced_rules:
            rule_elem = etree.SubElement(quality_rules, "rule")
            rule_elem.set("type", rule['type'])
            rule_elem.set("column", rule.get('column', 'all'))
            rule_elem.set("severity", rule['severity'])

            condition_elem = etree.SubElement(rule_elem, "condition")
            condition_elem.text = rule['condition']

            message_elem = etree.SubElement(rule_elem, "message")
            message_elem.text = rule['message']

            if 'explanation' in rule:
                exp_elem = etree.SubElement(rule_elem, "explanation")
                exp_elem.text = rule['explanation']

        # Add custom rules section if rules were applied
        if custom_rules:
            self.rules_manager.add_rules_to_xml(root, custom_rules)

        # Configuration notice
        has_config = bool(custom_rules) or any(user_config.values()) if user_config else False
        if not has_config:
            notice = etree.SubElement(root, "notice", level="warning")
            notice.text = (
                "NOTE: This analysis was run on raw data without a configuration or custom rules. "
                "The score reflects basic profiling but does not include validation against business rules "
                "and may therefore appear deceptively perfect. Use the UI to add quality checks."
            )

        path = os.path.join(output_dir, "analysis.xml")
        with open(path, "wb") as f:
            f.write(etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="utf-8"))
        return path

    def _identify_critical_columns(self, df, profile_results):
        """Identify columns that are critical for data quality"""
        critical_columns = {}

        if df is None:
            return critical_columns

        for col_name, col_info in profile_results['columns'].items():
            # ID columns
            if 'id' in col_name.lower() or col_name.lower().endswith('_id'):
                critical_columns[col_name] = "Identifier column - essential for data integrity"

            # High uniqueness columns
            elif col_info['uniqueness'] > 0.95:
                critical_columns[col_name] = "High uniqueness - potential primary key"

            # Columns with many missing values
            elif col_info['completeness'] < 0.8:
                critical_columns[col_name] = "Low completeness - significant missing data"

        return critical_columns

    def _identify_relevant_columns(self, df, profile_results):
        """Identify columns that are relevant for business analysis"""
        relevant_columns = {}

        if df is None:
            return relevant_columns

        for col_name, col_info in profile_results['columns'].items():
            # Numeric columns with good distribution
            if col_info.get('category') == 'numeric' and col_info['completeness'] > 0.9:
                relevant_columns[col_name] = "High-quality numeric data for analysis"

            # Date columns
            elif 'date' in col_name.lower() or 'time' in col_name.lower():
                relevant_columns[col_name] = "Temporal data for trend analysis"

            # Categorical columns with reasonable cardinality
            elif col_info.get('category') == 'categorical':
                unique_ratio = col_info['uniqueness']
                if 0.1 < unique_ratio < 0.8:
                    relevant_columns[col_name] = "Well-distributed categorical data"

        return relevant_columns

    def _assess_column_quality(self, series, col_info):
        """Assess quality issues for a specific column"""
        issues = []

        # Missing data issues
        if col_info['completeness'] < 0.95:
            severity = "high" if col_info['completeness'] < 0.8 else "medium"
            issues.append({
                'type': 'missing_data',
                'severity': severity,
                'description': f"Column has {(1-col_info['completeness'])*100:.1f}% missing values"
            })

        # Uniqueness issues
        if col_info['uniqueness'] < 0.1:
            issues.append({
                'type': 'low_uniqueness',
                'severity': 'medium',
                'description': "Column has very low uniqueness - may indicate data quality issues"
            })

        return issues

    def _generate_ai_recommendations(self, df, profile_results, critical_columns, relevant_columns):
        """Generate AI-powered recommendations for data quality improvement"""
        recommendations = []

        # Recommendation for missing data
        high_missing_cols = [col for col, info in profile_results['columns'].items() 
                           if info['completeness'] < 0.8]
        if high_missing_cols:
            recommendations.append({
                'priority': 'high',
                'category': 'data_completeness',
                'impact': 'Improves overall data reliability',
                'title': 'Address Missing Data Issues',
                'description': f"Columns {', '.join(high_missing_cols)} have significant missing data",
                'implementation': 'Consider data imputation, collection process improvements, or validation rules'
            })

        # Recommendation for data validation
        if critical_columns:
            recommendations.append({
                'priority': 'high',
                'category': 'data_validation',
                'impact': 'Prevents data integrity issues',
                'title': 'Implement Validation Rules',
                'description': 'Critical columns identified that need validation rules',
                'implementation': 'Add NOT NULL constraints and format validation for critical columns'
            })

        # Recommendation for data monitoring
        recommendations.append({
            'priority': 'medium',
            'category': 'monitoring',
            'impact': 'Enables proactive quality management',
            'title': 'Set Up Data Quality Monitoring',
            'description': 'Implement regular data quality checks and alerts',
            'implementation': 'Schedule automated quality assessments and set up alerting for quality degradation'
        })

        return recommendations

    def _generate_enhanced_quality_rules(self, df, profile_results):
        """Generate enhanced quality rules based on data analysis"""
        rules = []

        for col_name, col_info in profile_results['columns'].items():
            # Completeness rules
            if col_info['completeness'] > 0.95:
                rules.append({
                    'type': 'completeness',
                    'column': col_name,
                    'severity': 'error',
                    'condition': f"{col_name} IS NOT NULL",
                    'message': f"Column {col_name} should not have missing values",
                    'explanation': f"Based on current data completeness of {col_info['completeness']*100:.1f}%"
                })

            # Uniqueness rules for high-uniqueness columns
            if col_info['uniqueness'] > 0.9:
                rules.append({
                    'type': 'uniqueness',
                    'column': col_name,
                    'severity': 'error',
                    'condition': f"COUNT(DISTINCT {col_name}) = COUNT({col_name})",
                    'message': f"Column {col_name} should have unique values",
                    'explanation': f"Based on current uniqueness of {col_info['uniqueness']*100:.1f}%"
                })

        return rules

    def _generate_summary_output(self, basic_info, profile_results, original_filename, 
                                guid, analysis_time, overall_score, output_dir):
        """Generate enhanced summary output with timezone and LLM info"""

        # Create timezone-aware timestamp
        ny_tz = pytz.timezone('America/New_York')
        utc_tz = pytz.UTC

        dt = datetime.fromisoformat(analysis_time.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = utc_tz.localize(dt)

        ny_time = dt.astimezone(ny_tz)
        utc_time = dt.astimezone(utc_tz)

        summary_content = f"""Data Quality Analysis Summary
=====================================

Analysis ID: {guid}
Dataset: {original_filename}
Analysis Time (New York): {ny_time.strftime('%Y-%m-%d %H:%M:%S %Z')}
Analysis Time (UTC): {utc_time.strftime('%Y-%m-%d %H:%M:%S %Z')}
Overall Quality Score: {overall_score}

LLM Provider: {self.llm_client.provider}
LLM Model: {getattr(self.llm_client, 'model', 'unknown')}

Dataset Overview:
- Total Rows: {basic_info['total_rows']:,}
- Total Columns: {basic_info['total_columns']}
- Memory Usage: {basic_info.get('memory_usage', 'N/A')}

Column Summary:
"""

        for col_name, col_info in profile_results['columns'].items():
            summary_content += f"- {col_name}: {col_info['completeness']*100:.1f}% complete, "
            summary_content += f"{col_info['uniqueness']*100:.1f}% unique, "
            summary_content += f"Type: {col_info.get('category', 'unknown')}\n"

        path = os.path.join(output_dir, "summary.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(summary_content)
        return path

    def _generate_scoring_output(self, scoring_results, original_filename, 
                                guid, analysis_time, overall_score, output_dir):
        """Generate enhanced scoring output"""

        scoring_content = f"""Data Quality Scoring Report
===========================

Analysis ID: {guid}
Dataset: {original_filename}
Analysis Time: {analysis_time}
Overall Score: {overall_score}

Detailed Scoring Breakdown:
{scoring_results}

Actionable Guidance:
===================

Based on this analysis, consider the following improvements:

1. Data Completeness: Address any columns with missing values
2. Data Consistency: Implement validation rules for critical columns  
3. Data Accuracy: Set up regular quality monitoring and validation
4. Process Improvement: Review data collection and entry processes

Quality Improvement Recommendations:
- Implement automated data validation rules
- Set up regular data quality monitoring
- Establish data governance processes
- Train staff on data quality best practices
"""

        path = os.path.join(output_dir, "scoring.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(scoring_content)
        return path
