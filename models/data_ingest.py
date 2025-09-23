import pandas as pd
import os

class DataIngestor:
    @staticmethod
    def load_dataset(filepath):
        file_extension = os.path.splitext(filepath)[1].lower()
        if file_extension == '.csv':
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    return pd.read_csv(filepath, encoding=encoding)
                except UnicodeDecodeError:
                    continue
            raise ValueError("Could not decode CSV file")
        elif file_extension in ['.xlsx', '.xls']:
            return pd.read_excel(filepath)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")

    @staticmethod
    def get_basic_info(df):
        return {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'column_names': list(df.columns),
            'dtypes': df.dtypes.to_dict(),
            'memory_usage': df.memory_usage(deep=True).sum()
        }
