import pandas as pd
from typing import Dict, List, Any

class DataQualityScorer:
    """
    Calculates detailed data quality scores based on various metrics.
    """
    
    def __init__(self):
        self.weights = {
            'completeness': 0.3,
            'uniqueness': 0.2,
            'consistency': 0.2,
            'validity': 0.15,
            'accuracy': 0.15
        }
        self.scoring_details = []
    
    def calculate_overall_score(self, profile_results: Dict, custom_rules: List[Dict] = None) -> Dict:
        """
        Calculate overall data quality score with detailed breakdown.
        """
        self.scoring_details = []
        column_scores = {}
        
        for col_name, col_data in profile_results['columns'].items():
            column_score = self._calculate_column_score(col_name, col_data, custom_rules)
            column_scores[col_name] = column_score
        
        # Calculate overall score as weighted average of column scores
        total_score = sum(score['total_score'] for score in column_scores.values())
        overall_score = total_score / len(column_scores) if column_scores else 0
        
        return {
            'overall_score': round(overall_score, 2),
            'column_scores': column_scores,
            'scoring_details': self.scoring_details,
            'weights_used': self.weights
        }
    
    def _calculate_column_score(self, col_name: str, col_data: Dict, custom_rules: List[Dict] = None) -> Dict:
        """
        Calculate score for individual column.
        """
        scores = {}
        
        # Completeness score (0-100)
        completeness = col_data.get('completeness', 0)
        completeness_score = completeness * 100
        scores['completeness'] = completeness_score
        
        # Uniqueness score (0-100)
        uniqueness = col_data.get('uniqueness', 0)
        uniqueness_score = uniqueness * 100
        scores['uniqueness'] = uniqueness_score
        
        # Consistency score (placeholder - could be enhanced)
        consistency_score = self._calculate_consistency_score(col_data)
        scores['consistency'] = consistency_score
        
        # Validity score (placeholder - could be enhanced)
        validity_score = self._calculate_validity_score(col_data)
        scores['validity'] = validity_score
        
        # Accuracy score (placeholder - could be enhanced)
        accuracy_score = self._calculate_accuracy_score(col_data)
        scores['accuracy'] = accuracy_score
        
        # Apply custom rules if provided
        custom_score_adjustment = 0
        if custom_rules:
            custom_score_adjustment = self._apply_custom_rules(col_name, col_data, custom_rules)
        
        # Calculate weighted total
        weighted_total = (
            scores['completeness'] * self.weights['completeness'] +
            scores['uniqueness'] * self.weights['uniqueness'] +
            scores['consistency'] * self.weights['consistency'] +
            scores['validity'] * self.weights['validity'] +
            scores['accuracy'] * self.weights['accuracy']
        )
        
        total_score = max(0, min(100, weighted_total + custom_score_adjustment))
        
        # Add to scoring details
        self.scoring_details.append({
            'column': col_name,
            'individual_scores': scores,
            'custom_adjustment': custom_score_adjustment,
            'total_score': round(total_score, 2)
        })
        
        return {
            'individual_scores': scores,
            'custom_adjustment': custom_score_adjustment,
            'total_score': round(total_score, 2)
        }
    
    def _calculate_consistency_score(self, col_data: Dict) -> float:
        """
        Calculate consistency score based on data patterns.
        """
        # Placeholder implementation - could be enhanced with pattern analysis
        return 85.0  # Default good consistency score
    
    def _calculate_validity_score(self, col_data: Dict) -> float:
        """
        Calculate validity score based on data type conformance.
        """
        # Placeholder implementation - could be enhanced with data type validation
        return 80.0  # Default good validity score
    
    def _calculate_accuracy_score(self, col_data: Dict) -> float:
        """
        Calculate accuracy score based on expected vs actual values.
        """
        # Placeholder implementation - could be enhanced with reference data comparison
        return 75.0  # Default moderate accuracy score
    
    def _apply_custom_rules(self, col_name: str, col_data: Dict, custom_rules: List[Dict]) -> float:
        """
        Apply custom validation rules and return score adjustment.
        """
        adjustment = 0
        
        for rule in custom_rules:
            if rule.get('column') == col_name or rule.get('column') == '*':  # * means apply to all columns
                rule_type = rule.get('type')
                
                if rule_type == 'min_completeness':
                    threshold = rule.get('threshold', 0.9)
                    if col_data.get('completeness', 0) < threshold:
                        adjustment -= rule.get('penalty', 10)
                
                elif rule_type == 'min_uniqueness':
                    threshold = rule.get('threshold', 0.8)
                    if col_data.get('uniqueness', 0) < threshold:
                        adjustment -= rule.get('penalty', 5)
                
                elif rule_type == 'required_column':
                    # This would be handled at dataset level
                    pass
        
        return adjustment
    
    def generate_scoring_report(self, scoring_results: Dict) -> str:
        """
        Generate detailed scoring report text.
        """
        report = []
        report.append("DATA QUALITY SCORING REPORT")
        report.append("=" * 50)
        report.append(f"Overall Score: {scoring_results['overall_score']}/100")
        report.append("")
        
        report.append("SCORING METHODOLOGY:")
        report.append("-" * 20)
        for metric, weight in scoring_results['weights_used'].items():
            report.append(f"• {metric.capitalize()}: {weight*100}% weight")
        report.append("")
        
        report.append("COLUMN-BY-COLUMN BREAKDOWN:")
        report.append("-" * 30)
        
        for detail in scoring_results['scoring_details']:
            col_name = detail['column']
            scores = detail['individual_scores']
            total = detail['total_score']
            adjustment = detail['custom_adjustment']
            
            report.append(f"\n{col_name.upper()}:")
            report.append(f"  Completeness: {scores['completeness']:.1f}/100")
            report.append(f"  Uniqueness: {scores['uniqueness']:.1f}/100")
            report.append(f"  Consistency: {scores['consistency']:.1f}/100")
            report.append(f"  Validity: {scores['validity']:.1f}/100")
            report.append(f"  Accuracy: {scores['accuracy']:.1f}/100")
            
            if adjustment != 0:
                report.append(f"  Custom Rules Adjustment: {adjustment:+.1f}")
            
            report.append(f"  TOTAL SCORE: {total:.1f}/100")
        
        report.append("\n" + "=" * 50)
        report.append("SCORING LEGEND:")
        report.append("90-100: Excellent")
        report.append("80-89:  Good")
        report.append("70-79:  Fair")
        report.append("60-69:  Poor")
        report.append("0-59:   Critical Issues")
        
        return "\n".join(report)