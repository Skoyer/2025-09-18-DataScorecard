from datetime import datetime
from lxml import etree
from models.data_ingest import DataIngestor
from models.profiler import DataProfiler
from models.scoring import DataQualityScorer
from models.custom_rules import CustomRulesManager
import os
import uuid
from services.llm_client import LLMClient

class DataAnalyzer:
    def __init__(self, llm_provider='openai', ollama_model=None):
        self.ingestor = DataIngestor()
        self.profiler = DataProfiler()
        self.llm_client = LLMClient(
            provider_override=llm_provider,
            ollama_model_override=ollama_model
        )
        self.scorer = DataQualityScorer()
        self.rules_manager = CustomRulesManager()

    def analyze_dataset(self, filepath, filename, xml_filepath=None):
        df = self.ingestor.load_dataset(filepath)
        basic_info = self.ingestor.get_basic_info(df)
        profile_results = self.profiler.profile_dataset(df)

        # Parse custom rules from XML if provided
        custom_rules = []
        if xml_filepath:
            custom_rules = self.rules_manager.parse_rules_from_xml(xml_filepath)

        # Calculate detailed scores
        scoring_results = self.scorer.calculate_overall_score(profile_results, custom_rules)
        overall_score = scoring_results['overall_score']

        guid = self._generate_guid()
        analysis_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        dataset_name = os.path.splitext(filename)[0]
        output_dir = os.path.join('outputs', dataset_name, datetime.now().strftime('%Y%m%d%H%M%S'))
        os.makedirs(output_dir, exist_ok=True)

        # Generate LLM summary
        summary_text = self.llm_client.generate_summary(profile_results)
        
        summary_data = {
            'guid': guid,
            'analysis_time': analysis_time,
            'overall_score': overall_score,
            'summary_text': summary_text
        }

        # Generate all output files
        self._generate_summary_file(summary_data, output_dir)
        self._generate_scoring_file(scoring_results, output_dir)
        xml_path = self._generate_xml_output(profile_results, filename, guid, analysis_time, 
                                           overall_score, output_dir, custom_rules)
        
        return {
            'basic_info': type('obj', (), basic_info),
            'overall_score': overall_score,
            'categorized_columns': {
                'critical': [], 'relevant': [], 'nonessential': []
            },
            'summary': {'critical_count': 0, 'relevant_count': 0, 'nonessential_count': 0},
            'xml_file': os.path.basename(xml_path),
            'output_dir': output_dir,
            'custom_rules_applied': len(custom_rules)
        }

    def _generate_guid(self):
        return str(uuid.uuid4())

    def _generate_summary_file(self, summary_data, output_dir):
        summary_path = os.path.join(output_dir, 'summary.txt')
        with open(summary_path, 'w') as f:
            f.write(f"Analysis Summary\n")
            f.write(f"----------------\n")
            f.write(f"Dataset GUID: {summary_data['guid']}\n")
            f.write(f"Analysis Time: {summary_data['analysis_time']}\n")
            f.write(f"Overall Score: {summary_data['overall_score']}\n")
            f.write(f"\n")
            f.write(f"Summary:\n")
            f.write(f"{summary_data['summary_text']}\n")
        return summary_path

    def _generate_scoring_file(self, scoring_results, output_dir):
        scoring_path = os.path.join(output_dir, 'scoring.txt')
        scoring_report = self.scorer.generate_scoring_report(scoring_results)
        with open(scoring_path, 'w') as f:
            f.write(scoring_report)
        return scoring_path

    def _generate_xml_output(self, profile_results, original_filename, guid, analysis_time, 
                           overall_score, output_dir, custom_rules=None):
        root = etree.Element("analysis")
        root.set("guid", guid)
        root.set("analysis_time", analysis_time)
        root.set("overall_score", str(overall_score))

        dataset = etree.SubElement(root, "dataset", name=original_filename)
        for colname, col in profile_results['columns'].items():
            c = etree.SubElement(dataset, "column", name=colname)
            c.set("completeness", str(col['completeness']))
            c.set("uniqueness", str(col['uniqueness']))

        # Add custom rules section if rules were applied
        if custom_rules:
            self.rules_manager.add_rules_to_xml(root, custom_rules)
        
        path = os.path.join(output_dir, "analysis.xml")
        with open(path, "wb") as f:
            f.write(etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="utf-8"))
        return path