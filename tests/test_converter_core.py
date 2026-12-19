import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from conversor_core import converter_arquivo, converter_pasta, converter_para_texto
import conversor_core.converter as core


class ConverterCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_texto_para_markdown_preserva_utf8(self):
        source = self.root / "nota.txt"
        source.write_text("Olá, LLM!\nSegunda linha.", encoding="utf-8")
        self.assertEqual(converter_para_texto(source), "Olá, LLM!\nSegunda linha.\n")

    def test_csv_vira_tabela_markdown_e_escapa_pipe(self):
        source = self.root / "dados.csv"
        source.write_text("nome,valor\nA|B,2\n", encoding="utf-8")
        result = converter_para_texto(source)
        self.assertIn("| nome | valor |", result)
        self.assertIn("| A\\|B | 2 |", result)

    def test_json_valido_fica_em_bloco_de_codigo(self):
        source = self.root / "dados.json"
        source.write_text('{"cidade":"São Paulo","n":2}', encoding="utf-8")
        result = converter_para_texto(source, motor="nativo")
        self.assertTrue(result.startswith("```json\n"))
        self.assertIn('"cidade": "São Paulo"', result)
        self.assertTrue(result.endswith("```\n"))

    def test_converter_arquivo_cria_saida_e_reusa_cache(self):
        source = self.root / "memo.txt"
        source.write_text("cacheável", encoding="utf-8")
        cache_dir = self.root / "cache"
        with patch.object(core, "CACHE_DIR", cache_dir):
            first = converter_arquivo(source)
            second = converter_arquivo(source)
        self.assertTrue(first.ok)
        self.assertEqual(first.destino, self.root / "memo.txt.md")
        self.assertEqual(first.destino.read_text(encoding="utf-8"), "cacheável\n")
        self.assertFalse(first.do_cache)
        self.assertTrue(second.ok)
        self.assertTrue(second.do_cache)

    def test_respeita_limite_de_tamanho(self):
        source = self.root / "grande.txt"
        source.write_text("x", encoding="utf-8")
        result = converter_arquivo(source, max_mb=0)
        self.assertFalse(result.ok)
        self.assertIn("maior que 0 MB", result.mensagem)

    def test_varredura_recursiva_respeita_opcao(self):
        source = self.root / "entrada"
        nested = source / "sub"
        nested.mkdir(parents=True)
        (source / "raiz.txt").write_text("raiz", encoding="utf-8")
        (nested / "fundo.txt").write_text("fundo", encoding="utf-8")
        out = self.root / "saida"

        flat = converter_pasta(source, out, recursivo=False)
        deep = converter_pasta(source, out, recursivo=True)

        self.assertEqual([r.origem.name for r in flat], ["raiz.txt"])
        self.assertEqual({r.origem.name for r in deep}, {"raiz.txt", "fundo.txt"})
        self.assertTrue((out / "fundo.txt.md").exists())


if __name__ == "__main__":
    unittest.main()
