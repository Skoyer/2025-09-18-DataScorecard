import pandas as pd
import numpy as np
from datetime import datetime

class DataProfiler:
    def __init__(self):
        self.critical_threshold = 0.95
        self.relevant_threshold = 0.50

    def profile_dataset(self, df):
        results = {'dataset_info': {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'analysis_timestamp': datetime.now().isoformat()
        }, 'columns': {}}
        for column in df.columns:
            results['columns'][column] = self.profile_column(df, column)
        return results

    def profile_column(self, df, column_name):
        series = df[column_name]
        total_rows = len(series)
        non_null_count = series.count()
        null_count = series.isnull().sum()
        completeness = non_null_count / total_rows if total_rows else 0
        unique_count = series.nunique()
        uniqueness = unique_count / non_null_count if non_null_count else 0
        dtype_info = {'type': str(series.dtype)}
        return {
            'completeness': round(completeness,4),
            'uniqueness': round(uniqueness,4),
            'total_values': total_rows,
            'non_null_values': non_null_count,
            'null_values': null_count,
            'unique_values': unique_count,
            'data_type': dtype_info,
            'category': 'critical' if completeness>=0.95 and uniqueness>=0.95 else 'relevant' if completeness>=0.5 else 'nonessential',
            'recommendations': [],
            'great_expectations': []
        }
