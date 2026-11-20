"""Prépare la copie locale avec les prompts Queryfy d’origine."""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text()

def replace(old, new, expected=1):
    global source
    assert source.count(old) == expected, old
    source = source.replace(old, new)

replace(", BitsAndBytesConfig", "")
start = source.index("        self.bnb_config =")
end = source.index("        self.gpt_versions", start)
source = source[:start] + source[end:]
replace("import yaml", """import yaml
from modele_local import load_model""")
replace("        self.gpt_versions = gpt_versions", """        if gpt_versions:
            raise ValueError("Cette copie impose l’inférence locale avec gpt_versions: []")
        self.gpt_versions = gpt_versions""")
replace('        if self.gpt_models is not None and self.gpt_models[0] not in ref_item["generated_queries"].keys():', '        if self.gpt_versions:')
replace("        ref_item = self._result_dict", """        if not self._result_dict["data"]:
            print("Aucune question reconnue dans les réponses brutes.")
            return
        ref_item = self._result_dict""")
source, count = re.subn(
    r'model = AutoModelForCausalLM\.from_pretrained\(\s*cp,\s*device_map="auto",\s*quantization_config = self\.bnb_config,\s*trust_remote_code=True\s*\)\n            tokenizer = AutoTokenizer\.from_pretrained\(cp, trust_remote_code=True\)',
    "model, tokenizer = load_model(cp)", source,
)
assert count == 3
replace("from transformers import AutoModelForCausalLM, AutoTokenizer\n", "")
assert source.count(".to('cuda')") == 3
source = source.replace(".to('cuda')", ".to(m.device)", 1)
source = source.replace(".to('cuda')", ".to(model.device)")
replace("m.generate(input_ids, max_new_tokens=1024)", "m.generate(input_ids, attention_mask=torch.ones_like(input_ids), max_new_tokens=256, do_sample=False)")
replace("model.generate(input_ids, max_new_tokens=128)", "model.generate(input_ids, attention_mask=torch.ones_like(input_ids), max_new_tokens=128, do_sample=False)", expected=2)
replace('                questions += ', '                print("Réponse brute (questions):", repr(raw_response), flush=True)\n                questions += ')
replace("from modele_local import load_model", "from modele_local import load_model\nfrom requete_locale import extract_query")
start = source.index("        def prep_query(query):")
end = source.index("        for item in self._result_dict", start)
source = source[:start] + source[end:]
replace("query = prep_query(v)", "query = extract_query(v)")
compile(source, str(path), "exec")
path.write_text(source)
