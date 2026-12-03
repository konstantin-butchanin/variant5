"""Проверки грамматики варианта 5 и запуска программы."""
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from src.main import translate


class Tests(unittest.TestCase):
    def test_language(self):
        source = """--[[ два
        ряда ]] A <- +2; B <- {X: -4}; {N: {B: #(B)}, Z: 0,
        X: #(abs(-3)+mod(11,4)*A-5/2), Y: #((2+3)*4), E: {}}"""
        self.assertEqual(tomllib.loads(translate(source)), {
            "N": {"B": {"X": -4}}, "Z": 0, "X": 6.5, "Y": 20, "E": {},
        })

    def test_errors(self):
        for source in ["{x:1}", "{X:01}", "{X:1 Y:2}", "{X:#(A)}",
                       "{X:#(1/0)}", "--[[", "{X:1,X:2}", "A <- 2 {}"]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                translate(source)

    def test_examples(self):
        cases = {
            "server": {"PORT": 8080, "WORKERS": 8, "TIMEOUT": {"READ": 30}},
            "greenhouse": {"WATER": {"INTERVAL": 30, "PHASE": 1}},
        }
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "output.toml"
            for name, expected in cases.items():
                subprocess.run([sys.executable, "src/main.py", "-i",
                                f"examples/{name}.cfg", "-o", out], check=True)
                self.assertEqual(tomllib.loads(out.read_text()), expected)
