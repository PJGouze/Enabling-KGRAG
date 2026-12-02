from pathlib import Path
import platform,sys,json
from importlib.metadata import version
print(sys.version)
print(platform.platform(),platform.machine())
for name in 'enabling-kgrag','rdflib','pyparsing','streamlit','jsonschema':
    print(name,version(name))
print('Formal framework SHA-256:')
from hashlib import sha256
print(sha256(Path('docs/FORMAL-FRAMEWORK.md').read_bytes()).hexdigest())
