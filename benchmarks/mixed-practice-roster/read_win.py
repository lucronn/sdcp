"""Read the original Ubuntu terminal picture with the pinned English model."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image
from tesserocr import PSM, PyTessBaseAPI, tesseract_version

HERE=Path(__file__).resolve().parent
PICTURE="77e20b677056a9db81bb14f680bcb71aa4ed3fdade82c6de5a62321945f39c81"
MODEL="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def read_terminal(records, model):
    assert sha256((model/"eng.traineddata").read_bytes()).hexdigest()==MODEL
    name=PICTURE+".jpg"
    first,second = (records/role/"games/warehouse/pictures"/name for role in ("selected","trial"))
    assert first.read_bytes()==second.read_bytes() and sha256(first.read_bytes()).hexdigest()==PICTURE
    with Image.open(first) as image, PyTessBaseAPI(path=str(model),lang="eng",psm=PSM.SPARSE_TEXT) as reader:
        reader.SetImage(image)
        text=reader.GetUTF8Text()
    assert "A Winner is You!" in text.splitlines()
    return dict(picture_sha256=PICTURE,english_model_sha256=MODEL,engine=tesseract_version().splitlines()[0],
                mode="full-frame sparse text",text=text)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("tessdata",type=Path)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    result=read_terminal(args.records,args.tessdata)
    target=HERE/"ubuntu-win-text.json"
    if args.write:
        target.write_text(json.dumps(result,indent=2)+"\n")
    else:
        assert result==json.loads(target.read_bytes())
    print(result["text"])
