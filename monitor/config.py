import os
from pathlib import Path
from typing import Union

import toml
from mlcbase import ConfigDict, listdir


PathLikeType = Union[str, Path]


class ConfigFile(ConfigDict):
    def __init__(self, path: PathLikeType):
        assert Path(path).exists(), f"Config file '{path}' does not exist"
        self.parse(self, Path(path))

    def parse(self, cfg, path):
        if path.is_dir():
            for p in listdir(path, return_path=False):
                self.parse(cfg, path / p)
        else:
            if path.suffix == ".toml":
                key_name = os.path.basename(path)[:-5]
                cfg[key_name] = ConfigDict(toml.load(path))
