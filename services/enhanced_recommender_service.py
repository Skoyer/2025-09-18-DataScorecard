
"""
Enhanced Data Quality Recommender Service
Provides ML-enhanced recommendations for data quality configuration
"""

import pandas as pd
import numpy as np
import re
from typing import Dict, List, Any, Tuple
from collections import Counter

class EnhancedDataQualityRecommender:
    """
    Advanced recommender service with ML heuristics for data quality configuration
    """

    def __init__(self):
        # Common patterns for different data types
        self.patterns = {
            'email': {
                'regex': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                'confidence_threshold': 0.8,
                'description': 'Valid email address format'
            },
            'phone': {
                'regex': r'^\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}$',
                'confidence_threshold': 0.7,
                'description': 'US phone number format'
            },
            'ssn': {
                'regex': r'^\d{3}-?\d{2}-?\d{4}$',
                'confidence_threshold': 0.9,
                'description': 'Social Security Number format'
            },
            'zip_code': {
                'regex': r'^\d{5}(-\d{4})?$',
                'confidence_threshold': 0.8,
                'description': 'US ZIP code format'
            },
            'credit_card': {
                'regex': r'^\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}$',
                'confidence_threshold': 0.9,
                'description': 'Credit card number format'
            },
            'url': {
                'regex': r'^https?://[^\s/$.?#].[^\s]*$',
                'confidence_threshold': 0.8,
                'description': 'Web URL format'
            },
            'ip_address': {
                'regex': r'^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$',
                'confidence_threshold': 0.9,
                'description': 'IPv4 address format'
            }
        }

        # Common domain categories
        self.domain_categories = {
            'gender': {
                'values': ['Male', 'Female', 'M', 'F', 'Non-Binary', 'Other', 'Prefer Not to Say'],
                'variations': ['male', 'female', 'm', 'f', 'non-binary', 'other'],
                'confidence_threshold': 0.7
            },
            'status': {
                'values': ['Active', 'Inactive', 'Pending', 'Suspended', 'Cancelled'],
                'variations': ['active', 'inactive', 'pending', 'suspended', 'cancelled'],
                'confidence_threshold': 0.6
            },
            'priority': {
                'values': ['High', 'Medium', 'Low', 'Critical', 'Urgent'],
                'variations': ['high', 'medium', 'low', 'critical', 'urgent'],
                'confidence_threshold': 0.6
            },
            'boolean': {
                'values': ['Yes', 'No', 'True', 'False', '1', '0'],
                'variations': ['yes', 'no', 'true', 'false', 'y', 'n'],
                'confidence_threshold': 0.8
            },
            'country': {
                'values': ['US', 'USA', 'United States', 'CA', 'Canada', 'UK', 'United Kingdom'],
                'variations': ['us', 'usa', 'united states', 'ca', 'canada', 'uk', 'united kingdom'],
                'confidence_threshold': 0.5
            }
        }

        # Business criticality indicators
        self.criticality_indicators = {
            'id_keywords': ['id', 'key', 'identifier', 'uuid', 'guid', 'primary'],
            'name_keywords': ['name', 'title', 'label', 'description'],
            'contact_keywords': ['email', 'phone', 'address', 'contact'],
            'financial_keywords': ['amount', 'price', 'cost', 'revenue', 'payment'],
            'date_keywords': ['date', 'time', 'created', 'updated', 'modified']
        }

    def analyze_dataset_comprehensively(self, df: pd.DataFrame) -> Dict:
        """
        Comprehensive analysis of dataset to provide all recommendations
        """
        analysis = {
            'column_criticality': self.recommend_column_criticality(df),
            'data_types': self.recommend_data_types(df),
            'validation_rules': self.recommend_validation_rules(df),
            'uniqueness_constraints': self.recommend_uniqueness_constraints(df),
            'completeness_requirements': self.recommend_completeness_requirements(df),
            'consistency_rules': self.recommend_consistency_rules(df),
            'conformity_standards': self.recommend_conformity_standards(df),
            'overall_recommendations': []
        }

        # Generate overall recommendations
        analysis['overall_recommendations'] = self._generate_overall_recommendations(df, analysis)

        return analysis

    def recommend_column_criticality(self, df: pd.DataFrame) -> Dict:
        """
        Advanced column criticality recommendation using multiple heuristics
        """
        recommendations = {
            'critical': [],
            'important': [],
            'non_essential': [],
            'reasoning': {},
            'confidence_scores': {}
        }

        for col in df.columns:
            series = df[col]
            score_factors = {}

            # Factor 1: Uniqueness (high uniqueness suggests ID/key)
            uniqueness = series.nunique() / len(series) if len(series) > 0 else 0
            score_factors['uniqueness'] = uniqueness

            # Factor 2: Completeness (high completeness suggests importance)
            completeness = series.count() / len(series) if len(series) > 0 else 0
            score_factors['completeness'] = completeness

            # Factor 3: Column name analysis
            col_lower = col.lower()
            name_score = 0
            reasoning_parts = []

            # Check for ID/key indicators
            if any(keyword in col_lower for keyword in self.criticality_indicators['id_keywords']):
                name_score += 0.4
                reasoning_parts.append("Column name suggests identifier/key")

            # Check for contact information
            if any(keyword in col_lower for keyword in self.criticality_indicators['contact_keywords']):
                name_score += 0.3
                reasoning_parts.append("Contains contact information")

            # Check for financial data
            if any(keyword in col_lower for keyword in self.criticality_indicators['financial_keywords']):
                name_score += 0.3
                reasoning_parts.append("Contains financial data")

            # Check for temporal data
            if any(keyword in col_lower for keyword in self.criticality_indicators['date_keywords']):
                name_score += 0.2
                reasoning_parts.append("Contains temporal information")

            score_factors['name_analysis'] = name_score

            # Factor 4: Data type consistency
            type_consistency = self._calculate_type_consistency(series)
            score_factors['type_consistency'] = type_consistency

            # Calculate overall criticality score
            criticality_score = (
                uniqueness * 0.3 +
                completeness * 0.25 +
                name_score * 0.25 +
                type_consistency * 0.2
            )

            # Classify based on score and specific rules
            if uniqueness > 0.95 or (uniqueness > 0.8 and any(kw in col_lower for kw in ['id', 'key'])):
                category = 'critical'
                reasoning_parts.append(f"Very high uniqueness ({uniqueness:.1%})")
            elif criticality_score > 0.7:
                category = 'critical'
            elif criticality_score > 0.4 or completeness > 0.8:
                category = 'important'
            elif completeness < 0.3:
                category = 'non_essential'
                reasoning_parts.append(f"Low completeness ({completeness:.1%})")
            else:
                category = 'important'

            recommendations[category].append(col)
            recommendations['reasoning'][col] = reasoning_parts if reasoning_parts else ['Standard business field']
            recommendations['confidence_scores'][col] = criticality_score

        return recommendations

    def recommend_data_types(self, df: pd.DataFrame) -> Dict:
        """
        Advanced data type recommendation with confidence scoring
        """
        recommendations = {}

        for col in df.columns:
            series = df[col].dropna()

            if len(series) == 0:
                recommendations[col] = {
                    'suggested_type': 'unknown',
                    'confidence': 0.0,
                    'reasoning': 'No data available'
                }
                continue

            type_scores = {}
            sample_values = series.head(min(100, len(series))).astype(str)

            # Test numeric types
            numeric_score = self._test_numeric_type(series, sample_values)
            if numeric_score > 0:
                type_scores['numeric'] = numeric_score

            # Test date types
            date_score = self._test_date_type(sample_values)
            if date_score > 0:
                type_scores['date'] = date_score

            # Test pattern-based types (email, phone, etc.)
            for pattern_name, pattern_info in self.patterns.items():
                pattern_score = self._test_pattern_type(sample_values, pattern_info)
                if pattern_score > 0:
                    type_scores[pattern_name] = pattern_score

            # Test categorical types
            categorical_score = self._test_categorical_type(series)
            if categorical_score > 0:
                type_scores['categorical'] = categorical_score

            # Default to string if no other type matches well
            if not type_scores or max(type_scores.values()) < 0.5:
                type_scores['string'] = 0.9

            # Select best type
            best_type = max(type_scores.items(), key=lambda x: x[1])

            recommendations[col] = {
                'suggested_type': best_type[0],
                'confidence': best_type[1],
                'all_scores': type_scores,
                'reasoning': self._get_type_reasoning(best_type[0], best_type[1])
            }

        return recommendations

    def recommend_validation_rules(self, df: pd.DataFrame) -> Dict:
        """
        Recommend specific validation rules based on data analysis
        """
        recommendations = {}

        for col in df.columns:
            series = df[col].dropna()
            col_recommendations = []

            if len(series) == 0:
                continue

            # Pattern-based rules
            sample_values = series.head(100).astype(str)
            for pattern_name, pattern_info in self.patterns.items():
                match_rate = sample_values.str.match(pattern_info['regex'], na=False).mean()
                if match_rate >= pattern_info['confidence_threshold']:
                    col_recommendations.append({
                        'type': 'pattern',
                        'rule': {'pattern': pattern_info['regex']},
                        'confidence': match_rate,
                        'description': f"Validate {pattern_info['description']}",
                        'penalty': 15
                    })

            # Domain-based rules
            unique_values = set(series.astype(str).str.lower())
            for domain_name, domain_info in self.domain_categories.items():
                domain_values_lower = [v.lower() for v in domain_info['values'] + domain_info['variations']]
                overlap = len(unique_values & set(domain_values_lower))
                overlap_rate = overlap / len(unique_values) if unique_values else 0

                if overlap_rate >= domain_info['confidence_threshold']:
                    col_recommendations.append({
                        'type': 'domain',
                        'rule': {'domain': domain_info['values']},
                        'confidence': overlap_rate,
                        'description': f"Validate against {domain_name} categories",
                        'penalty': 10
                    })

            # Range-based rules for numeric data
            if pd.api.types.is_numeric_dtype(series):
                min_val, max_val = series.min(), series.max()
                col_recommendations.append({
                    'type': 'range',
                    'rule': {'min_value': min_val, 'max_value': max_val},
                    'confidence': 0.9,
                    'description': f"Validate numeric range [{min_val}, {max_val}]",
                    'penalty': 12
                })

            # Length-based rules for string data
            if series.dtype == 'object':
                lengths = series.astype(str).str.len()
                if lengths.std() < lengths.mean() * 0.5:  # Consistent lengths
                    avg_length = int(lengths.mean())
                    col_recommendations.append({
                        'type': 'length',
                        'rule': {'min_length': max(1, avg_length - 5), 'max_length': avg_length + 5},
                        'confidence': 0.7,
                        'description': f"Validate string length around {avg_length} characters",
                        'penalty': 8
                    })

            recommendations[col] = col_recommendations

        return recommendations

    def recommend_uniqueness_constraints(self, df: pd.DataFrame) -> Dict:
        """
        Recommend uniqueness constraints based on data analysis
        """
        recommendations = {
            'unique_columns': [],
            'composite_unique': [],
            'reasoning': {}
        }

        for col in df.columns:
            series = df[col]
            uniqueness = series.nunique() / len(series) if len(series) > 0 else 0

            # High uniqueness suggests unique constraint
            if uniqueness > 0.95:
                recommendations['unique_columns'].append(col)
                recommendations['reasoning'][col] = f"Very high uniqueness ({uniqueness:.1%})"
            elif uniqueness > 0.9 and any(kw in col.lower() for kw in ['id', 'key', 'identifier']):
                recommendations['unique_columns'].append(col)
                recommendations['reasoning'][col] = f"High uniqueness ({uniqueness:.1%}) + identifier naming"

        # Look for composite uniqueness (simplified heuristic)
        potential_composites = [col for col in df.columns if col not in recommendations['unique_columns']]
        if len(potential_composites) >= 2:
            # Test common composite patterns
            for i, col1 in enumerate(potential_composites):
                for col2 in potential_composites[i+1:]:
                    composite_uniqueness = len(df[[col1, col2]].drop_duplicates()) / len(df)
                    if composite_uniqueness > 0.95:
                        recommendations['composite_unique'].append([col1, col2])
                        recommendations['reasoning'][f"{col1}+{col2}"] = f"Composite uniqueness ({composite_uniqueness:.1%})"

        return recommendations

    def recommend_completeness_requirements(self, df: pd.DataFrame) -> Dict:
        """
        Recommend completeness requirements based on data patterns
        """
        recommendations = {
            'required_columns': [],
            'optional_columns': [],
            'reasoning': {}
        }

        for col in df.columns:
            series = df[col]
            completeness = series.count() / len(series) if len(series) > 0 else 0

            # High completeness suggests required field
            if completeness > 0.9:
                recommendations['required_columns'].append(col)
                recommendations['reasoning'][col] = f"High completeness ({completeness:.1%})"
            elif completeness < 0.5:
                recommendations['optional_columns'].append(col)
                recommendations['reasoning'][col] = f"Low completeness ({completeness:.1%}) suggests optional"
            else:
                # Check column name for required indicators
                col_lower = col.lower()
                if any(kw in col_lower for kw in ['id', 'name', 'email', 'required']):
                    recommendations['required_columns'].append(col)
                    recommendations['reasoning'][col] = f"Moderate completeness ({completeness:.1%}) but name suggests required"
                else:
                    recommendations['optional_columns'].append(col)
                    recommendations['reasoning'][col] = f"Moderate completeness ({completeness:.1%})"

        return recommendations

    def recommend_consistency_rules(self, df: pd.DataFrame) -> List[Dict]:
        """
        Recommend consistency rules based on column relationships
        """
        recommendations = []

        # Look for date pairs that might have ordering constraints
        date_columns = []
        for col in df.columns:
            if any(kw in col.lower() for kw in ['date', 'time', 'created', 'updated', 'start', 'end']):
                try:
                    pd.to_datetime(df[col].dropna().head(10))
                    date_columns.append(col)
                except:
                    pass

        # Recommend date ordering rules
        for i, col1 in enumerate(date_columns):
            for col2 in date_columns[i+1:]:
                if ('start' in col1.lower() and 'end' in col2.lower()) or                    ('created' in col1.lower() and 'updated' in col2.lower()):
                    recommendations.append({
                        'type': 'date_order',
                        'start_column': col1,
                        'end_column': col2,
                        'description': f"{col2} should be >= {col1}",
                        'confidence': 0.8
                    })

        return recommendations

    def recommend_conformity_standards(self, df: pd.DataFrame) -> Dict:
        """
        Recommend conformity standards for categorical and text fields
        """
        recommendations = {}

        for col in df.columns:
            series = df[col].dropna()

            if len(series) == 0 or series.dtype not in ['object']:
                continue

            col_recommendations = {}

            # Check for case inconsistencies
            string_values = series.astype(str)
            if len(string_values.unique()) != len(string_values.str.lower().unique()):
                # Case inconsistencies found
                most_common_case = Counter([
                    'upper' if val.isupper() else 'lower' if val.islower() else 'mixed'
                    for val in string_values if val.isalpha()
                ]).most_common(1)

                if most_common_case:
                    col_recommendations['case_rule'] = most_common_case[0][0]

            # Check for standard value variations
            unique_values = set(string_values.str.lower())
            for domain_name, domain_info in self.domain_categories.items():
                domain_values_lower = set(v.lower() for v in domain_info['values'])
                if len(unique_values & domain_values_lower) > 0:
                    col_recommendations['standard_values'] = domain_info['values']
                    break

            if col_recommendations:
                recommendations[col] = col_recommendations

        return recommendations

    # Helper methods
    def _calculate_type_consistency(self, series: pd.Series) -> float:
        """Calculate how consistent the data types are in a series"""
        if len(series) == 0:
            return 0.0

        # Sample values and check type consistency
        sample = series.dropna().head(100)
        type_counts = Counter(type(val).__name__ for val in sample)
        most_common_type_count = type_counts.most_common(1)[0][1]

        return most_common_type_count / len(sample)

    def _test_numeric_type(self, series: pd.Series, sample_values: pd.Series) -> float:
        """Test if series is numeric type"""
        if pd.api.types.is_numeric_dtype(series):
            return 0.95

        # Test if string values can be converted to numeric
        numeric_count = 0
        for val in sample_values:
            try:
                float(val)
                numeric_count += 1
            except:
                pass

        return numeric_count / len(sample_values) if len(sample_values) > 0 else 0

    def _test_date_type(self, sample_values: pd.Series) -> float:
        """Test if series contains date values"""
        date_patterns = [
            r'^\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'^\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
            r'^\d{2}-\d{2}-\d{4}',  # MM-DD-YYYY
        ]

        max_score = 0
        for pattern in date_patterns:
            match_rate = sample_values.str.match(pattern, na=False).mean()
            max_score = max(max_score, match_rate)

        return max_score

    def _test_pattern_type(self, sample_values: pd.Series, pattern_info: Dict) -> float:
        """Test if series matches a specific pattern"""
        match_rate = sample_values.str.match(pattern_info['regex'], na=False).mean()
        return match_rate if match_rate >= pattern_info['confidence_threshold'] else 0

    def _test_categorical_type(self, series: pd.Series) -> float:
        """Test if series is categorical"""
        unique_count = series.nunique()
        total_count = len(series)

        if unique_count <= 10 and unique_count > 1:
            return min(0.9, (10 - unique_count) / 10 + 0.1)

        return 0

    def _get_type_reasoning(self, type_name: str, confidence: float) -> str:
        """Get reasoning for type recommendation"""
        confidence_desc = "high" if confidence > 0.8 else "medium" if confidence > 0.6 else "low"
        return f"{type_name.title()} type detected with {confidence_desc} confidence ({confidence:.1%})"

    def _generate_overall_recommendations(self, df: pd.DataFrame, analysis: Dict) -> List[str]:
        """Generate overall recommendations based on analysis"""
        recommendations = []

        # Data quality recommendations
        critical_count = len(analysis['column_criticality']['critical'])
        total_columns = len(df.columns)

        if critical_count / total_columns > 0.5:
            recommendations.append("High proportion of critical columns detected - consider reviewing criticality assignments")

        if critical_count == 0:
            recommendations.append("No critical columns identified - consider defining key business columns as critical")

        # Validation rules recommendations
        columns_with_rules = sum(1 for rules in analysis['validation_rules'].values() if rules)
        if columns_with_rules / total_columns < 0.3:
            recommendations.append("Few validation rules suggested - consider adding more specific business rules")

        # Completeness recommendations
        required_count = len(analysis['completeness_requirements']['required_columns'])
        if required_count / total_columns < 0.2:
            recommendations.append("Few required columns identified - review which fields are mandatory for your business")

        return recommendations

# Usage example
if __name__ == "__main__":
    # Example usage
    recommender = EnhancedDataQualityRecommender()

    # Mock DataFrame for testing
    import pandas as pd
    df = pd.DataFrame({
        'CustomerID': ['CUST-001', 'CUST-002', 'CUST-003'],
        'Email': ['john@example.com', 'jane@example.com', 'bob@example.com'],
        'Status': ['Active', 'Inactive', 'Active'],
        'Notes': ['', 'Some notes', '']
    })

    analysis = recommender.analyze_dataset_comprehensively(df)
    print("Analysis complete:", analysis.keys())
