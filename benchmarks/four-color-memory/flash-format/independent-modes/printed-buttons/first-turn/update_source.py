"""Make the already selected memory handler and its unchanged alphabet cheaper to start."""
from argparse import ArgumentParser
import ast
import base64
from hashlib import sha256
from pathlib import Path
import zlib

EXPECTED_FEATURES = "7a948970836a6c095820886b4edf52d101f12a3fd85535f96334ed5a46532976"


def update(source):
    agent = source/"agent.py"
    old = agent.read_text()
    boundary = "        from minefield import Minefield, minefield_rules\n"
    assert old.count(boundary)==1
    agent.write_text(old.replace(boundary,"        if self.flash is not None:\n            return\n"+boundary))
    module = source/"button_print.py"
    prefix,table = module.read_text().split("\nREFERENCE = ")
    assert prefix.count("base64.b85decode(REFERENCE)")==1
    compressed = base64.b85decode(ast.literal_eval(table))
    assert sha256(zlib.decompress(compressed)).hexdigest()==EXPECTED_FEATURES
    encoded=base64.b64encode(compressed).decode("ascii")
    lines=["    b\""+encoded[i:i+100]+"\"" for i in range(0,len(encoded),100)]
    module.write_text(prefix.replace("base64.b85decode(REFERENCE)","base64.b64decode(REFERENCE)")
                      +"\nREFERENCE = (\n"+"\n".join(lines)+"\n)\n")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    update(cli.parse_args().source)
