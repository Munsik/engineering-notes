"""Download the four pinned public files or verify the local copies."""
import hashlib
from pathlib import Path
from subprocess import run

FILES = {
    "e5": ("intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3",
           "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665",
           "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
    "mm": ("cross-encoder/mmarco-mMiniLMv2-L12-H384-v1", "1427fd652930e4ba29e8149678df786c240d8825",
           "3e9a03ed1e966f7c5288dd4230e3d6a9bf5e3a170a06f1f4241c5bca12c6487c",
           "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626"),
}


def verify(root):
    for key, (repo, rev, weights, tokenizer) in FILES.items():
        for name, expected in [('onnx/model.onnx', weights), ('tokenizer.json', tokenizer)]:
            path = Path(root) / key / Path(name).name
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                run(['curl', '-fLsS', '--retry', '3', '-o', str(path),
                     f'https://huggingface.co/{repo}/resolve/{rev}/{name}'], check=True)
            with path.open('rb') as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
                    raise ValueError(f'Checksum mismatch: {path}')
