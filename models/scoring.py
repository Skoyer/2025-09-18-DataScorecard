import pandas as pd
import numpy as np
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta

class InvertedDataQualityScorer:
    """
    Inverted Data Quality Scorecard Framework
    
    Scoring Philosophy:
    - 0 = Perfect data quality
    - Higher scores = More quality issues (penalty-based)
    - Components: Metadata, Uniqueness, Validity, Completeness, Consistency, Conformity, Timeliness
    """
    
    def __init__(self):
        # Core 5 components + 2 optional
        self.components = {
            'metadata_completeness': {'weight': 0.15, 'enabled': True},
            'uniqueness': {'weight': 0.15, 'enabled': True}, 
            'validity': {'weight': 0.20, 'enabled': True},
            'completeness': {'weight': 0.15, 'enabled': True},
            'consistency': {'weight': 0.15, 'enabled': True},
            'conformity': {'weight': 0.10, 'enabled': True},
            'timeliness': {'weight': 0.10, 'enabled': False}  # Stub for later
        }
        
        # Quality thresholds for reporting
        self.quality_thresholds = {
            'excellent': 0.1,
            'good': 0.3, 
            'poor': 0.6,
            'critical': 1.0
        }
        
        self.scoring_details = []
        self.diagnostics = []
        self.actionable_guidance = []
    
    def calculate_inverted_score(self, df: pd.DataFrame, user_config: Dict, 
                               custom_rules: List[Dict] = None) -> Dict:
        """
        Calculate inverted data quality score with detailed breakdown.
        
        Args:
            df: Dataset to analyze
            user_config: User-provided configuration with critical columns, rules, etc.
            custom_rules: Additional custom validation rules
            
        Returns:
            Dict with overall score, component scores, diagnostics, and guidance
        """
        self.scoring_details = []
        self.diagnostics = []
        self.actionable_guidance = []
        
        component_scores = {}
        
        # Extract user configuration
        critical_columns = user_config.get('critical_columns', [])
        column_metadata = user_config.get('column_metadata', {})
        business_rules = user_config.get('business_rules', {})
        
        # Calculate each component score
        if self.components['metadata_completeness']['enabled']:
            component_scores['metadata_completeness'] = self._score_metadata_completeness(
                df, critical_columns, column_metadata
            )
            
        if self.components['uniqueness']['enabled']:
            component_scores['uniqueness'] = self._score_uniqueness(
                df, user_config.get('unique_columns', [])
            )
            
        if self.components['validity']['enabled']:
            component_scores['validity'] = self._score_validity(
                df, business_rules, custom_rules
            )
            
        if self.components['completeness']['enabled']:
            component_scores['completeness'] = self._score_completeness(
                df, critical_columns
            )
            
        if self.components['consistency']['enabled']:
            component_scores['consistency'] = self._score_consistency(
                df, user_config.get('consistency_rules', [])
            )
            
        if self.components['conformity']['enabled']:
            component_scores['conformity'] = self._score_conformity(
                df, user_config.get('conformity_rules', {})
            )
            
        # Timeliness - stub for future implementation
        if self.components['timeliness']['enabled']:
            component_scores['timeliness'] = self._score_timeliness_stub(df)
        
        # Calculate weighted overall score
        total_weight = sum(comp['weight'] for comp in self.components.values() if comp['enabled'])
        overall_score = sum(
            score * self.components[comp]['weight']
            for comp, score in component_scores.items()
        ) / total_weight if total_weight > 0 else 0

        # Ensure overall_score is numeric before rounding; if not, mark as N/A
        try:
            overall_numeric = float(overall_score)
            overall_rounded = round(overall_numeric, 4)
            quality_level = self._get_quality_level(overall_numeric)
        except Exception:
            overall_rounded = "N/A"
            quality_level = "Not Evaluated"

        return {
            'overall_score': overall_rounded,
            'quality_level': quality_level,
            'component_scores': component_scores,
            'scoring_details': self.scoring_details,
            'diagnostics': self.diagnostics,
            'actionable_guidance': self.actionable_guidance,
            'components_used': {k: v for k, v in self.components.items() if v['enabled']}
        }
    
    def _score_metadata_completeness(self, df: pd.DataFrame, critical_columns: List[str], 
                                   column_metadata: Dict) -> float:
        """
        Score: (Missing Metadata Fields ÷ Required Metadata Fields) per critical column
        """
        if not critical_columns:
            self.actionable_guidance.append("Define critical columns to enable metadata scoring")
            return 0.0
            
        required_fields = ['business_definition', 'datatype', 'domain_rules']
        total_missing = 0
        total_required = len(critical_columns) * len(required_fields)
        
        for col in critical_columns:
            if col not in df.columns:
                total_missing += len(required_fields)
                self.diagnostics.append(f"Critical column '{col}' not found in dataset")
                continue
                
            col_metadata = column_metadata.get(col, {})
            for field in required_fields:
                if not col_metadata.get(field):
                    total_missing += 1
                    
            if not col_metadata:
                self.actionable_guidance.append(
                    f"Provide metadata for critical column '{col}': business definition, datatype, domain rules"
                )
        
        score = total_missing / total_required if total_required > 0 else 0
        self.scoring_details.append(f"Metadata Completeness: {total_missing}/{total_required} missing fields")
        return score
    
    def _score_uniqueness(self, df: pd.DataFrame, unique_columns: List[str]) -> float:
        """
        Score: Duplicates ÷ Total Rows for unique key columns
        """
        if not unique_columns:
            self.actionable_guidance.append("Define unique key columns to enable uniqueness scoring")
            return 0.0
            
        total_duplicates = 0
        total_rows = len(df)
        valid_columns = []
        
        for col in unique_columns:
            if col in df.columns:
                duplicates = df[col].duplicated().sum()
                total_duplicates += duplicates
                valid_columns.append(col)
                
                if duplicates > 0:
                    self.diagnostics.append(
                        f"Column '{col}': {duplicates} duplicate values out of {total_rows} ({duplicates/total_rows:.1%})"
                    )
            else:
                self.diagnostics.append(f"Unique column '{col}' not found in dataset")
        
        if not valid_columns:
            return 0.0
            
        # Average duplicate rate across unique columns
        avg_duplicate_rate = total_duplicates / (total_rows * len(valid_columns)) if total_rows > 0 else 0
        self.scoring_details.append(f"Uniqueness: {total_duplicates} total duplicates across {len(valid_columns)} unique columns")
        return avg_duplicate_rate
    
    def _score_validity(self, df: pd.DataFrame, business_rules: Dict, 
                       custom_rules: List[Dict] = None) -> float:
        """
        Score: Invalid Values ÷ Total Records per column, averaged across columns with rules
        """
        all_rules = list(business_rules.items()) if business_rules else []
        if custom_rules:
            all_rules.extend([(rule.get('column'), rule) for rule in custom_rules if rule.get('column')])
        
        if not all_rules:
            self.actionable_guidance.append("Define validation rules (regex, domains, ranges) to enable validity scoring")
            return 0.0
        
        column_scores = []
        
        for col, rules in all_rules:
            if col not in df.columns:
                continue
                
            invalid_count = 0
            total_count = len(df[col].dropna())  # Exclude nulls from validity check
            
            if total_count == 0:
                continue
                
            # Process different rule types
            if isinstance(rules, dict):
                # Regex pattern validation
                if 'pattern' in rules:
                    pattern = rules['pattern']
                    invalid_count += (~df[col].astype(str).str.match(pattern, na=False)).sum()
                
                # Domain membership validation  
                if 'domain' in rules:
                    domain = rules['domain']
                    invalid_count += (~df[col].isin(domain)).sum()
                
                # Numeric range validation
                if 'min_value' in rules or 'max_value' in rules:
                    min_val = rules.get('min_value', float('-inf'))
                    max_val = rules.get('max_value', float('inf'))
                    invalid_count += (~df[col].between(min_val, max_val, inclusive='both')).sum()
            
            if invalid_count > 0:
                invalid_rate = invalid_count / total_count
                column_scores.append(invalid_rate)
                self.diagnostics.append(
                    f"Column '{col}': {invalid_count} invalid entries out of {total_count} ({invalid_rate:.1%})"
                )
            else:
                column_scores.append(0.0)
        
        avg_score = sum(column_scores) / len(column_scores) if column_scores else 0
        self.scoring_details.append(f"Validity: Average {avg_score:.1%} invalid values across {len(column_scores)} validated columns")
        return avg_score
    
    def _score_completeness(self, df: pd.DataFrame, critical_columns: List[str]) -> float:
        """
        Score: Missing Values ÷ Total Records per critical column
        """
        if not critical_columns:
            self.actionable_guidance.append("Define critical columns to enable completeness scoring")
            return 0.0
        
        column_scores = []
        
        for col in critical_columns:
            if col not in df.columns:
                self.diagnostics.append(f"Critical column '{col}' not found in dataset")
                continue
                
            missing_count = df[col].isnull().sum() + (df[col] == '').sum()
            total_count = len(df)
            missing_rate = missing_count / total_count if total_count > 0 else 0
            
            column_scores.append(missing_rate)
            
            if missing_count > 0:
                self.diagnostics.append(
                    f"Column '{col}': {missing_count} missing values out of {total_count} ({missing_rate:.1%})"
                )
        
        avg_score = sum(column_scores) / len(column_scores) if column_scores else 0
        self.scoring_details.append(f"Completeness: Average {avg_score:.1%} missing values across {len(column_scores)} critical columns")
        return avg_score
    
    def _score_consistency(self, df: pd.DataFrame, consistency_rules: List[Dict]) -> float:
        """
        Score: Inconsistent rows ÷ applicable rows for cross-column rules
        """
        if not consistency_rules:
            self.actionable_guidance.append("Define consistency rules (e.g., EndDate >= StartDate) to enable consistency scoring")
            return 0.0
        
        violation_scores = []
        
        for rule in consistency_rules:
            rule_type = rule.get('type')
            
            if rule_type == 'date_order':
                start_col = rule.get('start_column')
                end_col = rule.get('end_column')
                
                if start_col in df.columns and end_col in df.columns:
                    # Convert to datetime if needed
                    start_dates = pd.to_datetime(df[start_col], errors='coerce')
                    end_dates = pd.to_datetime(df[end_col], errors='coerce')
                    
                    # Count violations where end < start
                    violations = (end_dates < start_dates).sum()
                    applicable_rows = (~start_dates.isnull() & ~end_dates.isnull()).sum()
                    
                    if applicable_rows > 0:
                        violation_rate = violations / applicable_rows
                        violation_scores.append(violation_rate)
                        
                        if violations > 0:
                            self.diagnostics.append(
                                f"Date consistency: {violations} rows where {end_col} < {start_col} ({violation_rate:.1%})"
                            )
            
            # Add more consistency rule types here (referential integrity, etc.)
        
        avg_score = sum(violation_scores) / len(violation_scores) if violation_scores else 0
        self.scoring_details.append(f"Consistency: Average {avg_score:.1%} violations across {len(violation_scores)} rules")
        return avg_score
    
    def _score_conformity(self, df: pd.DataFrame, conformity_rules: Dict) -> float:
        """
        Score: Non-standard entries ÷ total entries for standardization rules
        """
        if not conformity_rules:
            self.actionable_guidance.append("Define conformity rules (standard formats, case rules) to enable conformity scoring")
            return 0.0
        
        column_scores = []
        
        for col, standards in conformity_rules.items():
            if col not in df.columns:
                continue
                
            non_standard_count = 0
            total_count = len(df[col].dropna())
            
            if total_count == 0:
                continue
            
            # Standard values check
            if 'standard_values' in standards:
                standard_vals = standards['standard_values']
                non_standard_count += (~df[col].isin(standard_vals)).sum()
            
            # Case standardization check
            if 'case_rule' in standards:
                case_rule = standards['case_rule']
                if case_rule == 'upper':
                    non_standard_count += (df[col].astype(str) != df[col].astype(str).str.upper()).sum()
                elif case_rule == 'lower':
                    non_standard_count += (df[col].astype(str) != df[col].astype(str).str.lower()).sum()
            
            if non_standard_count > 0:
                non_standard_rate = non_standard_count / total_count
                column_scores.append(non_standard_rate)
                self.diagnostics.append(
                    f"Column '{col}': {non_standard_count} non-standard entries out of {total_count} ({non_standard_rate:.1%})"
                )
            else:
                column_scores.append(0.0)
        
        avg_score = sum(column_scores) / len(column_scores) if column_scores else 0
        self.scoring_details.append(f"Conformity: Average {avg_score:.1%} non-standard values across {len(column_scores)} columns")
        return avg_score
    
    def _score_timeliness_stub(self, df: pd.DataFrame) -> float:
        """
        Stub for timeliness scoring - to be implemented later
        """
        self.scoring_details.append("Timeliness: Not implemented yet (stub)")
        self.actionable_guidance.append("Timeliness scoring will be available in future version")
        return 0.0
    
    def _get_quality_level(self, score: float) -> str:
        """Convert numeric score to quality level description"""
        if score <= self.quality_thresholds['excellent']:
            return 'Excellent'
        elif score <= self.quality_thresholds['good']:
            return 'Good'
        elif score <= self.quality_thresholds['poor']:
            return 'Poor'
        else:
            return 'Critical'
    
    def get_component_weights(self) -> Dict:
        """Return current component weights for configuration"""
        return {k: v['weight'] for k, v in self.components.items() if v['enabled']}
    
    def update_component_weights(self, new_weights: Dict):
        """Update component weights"""
        for component, weight in new_weights.items():
            if component in self.components:
                self.components[component]['weight'] = weight
    
    def enable_component(self, component: str, enabled: bool = True):
        """Enable or disable a scoring component"""
        if component in self.components:
            self.components[component]['enabled'] = enabled


class DataQualityRecommender:
    """
    ML-enhanced recommender service for suggesting critical columns, 
    data types, and validation rules based on data profiling.
    """
    
    def __init__(self):
        self.common_patterns = {
            'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
            'phone': r'^\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}$',
            'ssn': r'^\d{3}-?\d{2}-?\d{4}$',
            'zip_code': r'^\d{5}(-\d{4})?$',
            'credit_card': r'^\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}$'
        }
        
        self.common_domains = {
            'gender': ['Male', 'Female', 'Non-Binary', 'Other', 'Prefer Not to Say'],
            'status': ['Active', 'Inactive', 'Pending', 'Suspended'],
            'priority': ['High', 'Medium', 'Low', 'Critical'],
            'boolean': ['Yes', 'No', 'True', 'False', '1', '0']
        }
    
    def recommend_critical_columns(self, df: pd.DataFrame) -> Dict:
        """
        Recommend which columns should be marked as critical based on data characteristics
        """
        recommendations = {
            'critical': [],
            'important': [],
            'non_essential': [],
            'reasoning': {}
        }
        
        for col in df.columns:
            series = df[col]
            
            # Calculate key metrics
            completeness = series.count() / len(series)
            uniqueness = series.nunique() / series.count() if series.count() > 0 else 0
            
            # Heuristics for criticality
            reasoning = []
            
            # High uniqueness suggests ID/key column
            if uniqueness > 0.95:
                recommendations['critical'].append(col)
                reasoning.append("High uniqueness (likely ID/key column)")
            
            # High completeness + moderate uniqueness suggests important business field
            elif completeness > 0.9 and uniqueness > 0.1:
                recommendations['important'].append(col)
                reasoning.append("High completeness with good diversity")
            
            # Low completeness suggests optional field
            elif completeness < 0.5:
                recommendations['non_essential'].append(col)
                reasoning.append("Low completeness (likely optional)")
            
            else:
                recommendations['important'].append(col)
                reasoning.append("Standard business field")
            
            recommendations['reasoning'][col] = reasoning
        
        return recommendations
    
    def recommend_data_types_and_rules(self, df: pd.DataFrame) -> Dict:
        """
        Recommend data types and validation rules based on column content analysis
        """
        recommendations = {}
        
        for col in df.columns:
            series = df[col].dropna()
            
            if len(series) == 0:
                continue
            
            col_recommendations = {
                'suggested_type': 'string',
                'validation_rules': [],
                'confidence': 0.0
            }
            
            # Analyze column content
            sample_values = series.head(100).astype(str)
            
            # Check for numeric patterns
            if series.dtype in ['int64', 'float64'] or sample_values.str.match(r'^\d+\.?\d*$').mean() > 0.8:
                col_recommendations['suggested_type'] = 'numeric'
                
                if series.dtype == 'int64' or sample_values.str.match(r'^\d+$').mean() > 0.9:
                    col_recommendations['suggested_type'] = 'integer'
                
                # Suggest range validation for numeric columns
                if series.dtype in ['int64', 'float64']:
                    min_val, max_val = series.min(), series.max()
                    col_recommendations['validation_rules'].append({
                        'type': 'range',
                        'min_value': min_val,
                        'max_value': max_val
                    })
            
            # Check for date patterns
            elif sample_values.str.match(r'^\d{4}-\d{2}-\d{2}').mean() > 0.8:
                col_recommendations['suggested_type'] = 'date'
                col_recommendations['validation_rules'].append({
                    'type': 'date_format',
                    'format': 'YYYY-MM-DD'
                })
            
            # Check for common patterns
            else:
                for pattern_name, pattern in self.common_patterns.items():
                    if sample_values.str.match(pattern).mean() > 0.8:
                        col_recommendations['suggested_type'] = pattern_name
                        col_recommendations['validation_rules'].append({
                            'type': 'pattern',
                            'pattern': pattern
                        })
                        col_recommendations['confidence'] = sample_values.str.match(pattern).mean()
                        break
                
                # Check for categorical data with limited domains
                unique_values = series.unique()
                if len(unique_values) <= 10 and len(unique_values) > 1:
                    # Check if it matches common domain patterns
                    for domain_name, domain_values in self.common_domains.items():
                        overlap = len(set(unique_values) & set(domain_values))
                        if overlap / len(unique_values) > 0.7:
                            col_recommendations['suggested_type'] = 'categorical'
                            col_recommendations['validation_rules'].append({
                                'type': 'domain',
                                'domain': domain_values,
                                'suggested_domain': domain_name
                            })
                            col_recommendations['confidence'] = overlap / len(unique_values)
                            break
            
            recommendations[col] = col_recommendations
        
        return recommendations


# Backward compatibility wrapper (optional)
class DataQualityScorer(InvertedDataQualityScorer):
    """
    Backward compatibility wrapper for existing code
    """
    def __init__(self):
        super().__init__()
        import warnings
        warnings.warn("DataQualityScorer is deprecated. Use InvertedDataQualityScorer instead.", 
                     DeprecationWarning, stacklevel=2)
    
    def calculate_overall_score(self, profile_results: Dict, custom_rules: List[Dict] = None) -> Dict:
        """Legacy method - converts old format to new format"""
        # This would need implementation to convert old profile_results format
        # to new user_config format for backward compatibility
        pass