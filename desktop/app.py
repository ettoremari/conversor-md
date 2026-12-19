"""App desktop (PySide6, LGPL): arraste arquivos/pastas e receba .md. Opcional: monitorar uma pasta."""
import importlib.util
import sys
import tempfile
import traceback
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QVBoxLayout, QWidget,
)

from conversor_core import converter_arquivo, converter_pasta


class Worker(QThread):
    linha = Signal(str)

    def __init__(self, caminhos, saida, motor, recursivo):
        super().__init__()
        self.caminhos, self.saida, self.motor, self.recursivo = caminhos, saida, motor, recursivo

    def _log(self, r):
        self.linha.emit(("✔ " if r.ok else "✘ ") + f"{r.origem.name}  {r.mensagem}")

    def run(self):
        for c in self.caminhos:
            p = Path(c)
            if p.is_dir():
                converter_pasta(p, self.saida, self.recursivo, self.motor,
                                ao_progredir=self._log)
            else:
                self._log(converter_arquivo(p, self.saida, self.motor))


class Janela(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Conversor para Markdown")
        self.resize(560, 460)
        self.setAcceptDrops(True)
        self.saida = None
        self.vigiadas: set[str] = set()
        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self._pasta_mudou)

        self.log = QTextEdit(readOnly=True)
        self.log.setPlaceholderText("Arraste arquivos ou pastas para cá…")
        self.motor = QComboBox()
        motores = ["auto", "markitdown"]
        for pacote, motor in (("docling", "docling"), ("pymupdf4llm", "pymupdf")):
            try:
                if importlib.util.find_spec(pacote) is not None:
                    motores.append(motor)
            except (ImportError, ValueError):
                pass
        self.motor.addItems(motores)
        self.recursivo = QCheckBox("Incluir subpastas")
        self.monitorar = QCheckBox("Monitorar pasta…")
        self.monitorar.toggled.connect(self._alternar_monitor)
        self.lbl_saida = QLabel("Saída: ao lado do original")
        b_saida = QPushButton("Escolher pasta de saída")
        b_saida.clicked.connect(self._escolher_saida)
        b_abrir = QPushButton("Adicionar arquivos…")
        b_abrir.clicked.connect(self._abrir)

        topo = QHBoxLayout()
        for w in (QLabel("Motor:"), self.motor, self.recursivo, self.monitorar):
            topo.addWidget(w)
        base = QHBoxLayout()
        base.addWidget(b_abrir)
        base.addWidget(b_saida)
        lay = QVBoxLayout(self)
        for item in (topo, self.lbl_saida, self.log, base):
            lay.addLayout(item) if hasattr(item, "addWidget") else lay.addWidget(item)

    # --- arrastar e soltar
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self._converter([u.toLocalFile() for u in e.mimeData().urls()])

    # --- ações
    def _abrir(self):
        arqs, _ = QFileDialog.getOpenFileNames(self, "Escolher arquivos")
        if arqs:
            self._converter(arqs)

    def _escolher_saida(self):
        d = QFileDialog.getExistingDirectory(self, "Pasta de saída")
        if d:
            self.saida = d
            self.lbl_saida.setText(f"Saída: {d}")

    def _converter(self, caminhos):
        self.w = Worker(caminhos, self.saida, self.motor.currentText(),
                        self.recursivo.isChecked())
        self.w.linha.connect(self.log.append)
        self.w.start()

    def _alternar_monitor(self, ligado):
        if ligado:
            d = QFileDialog.getExistingDirectory(self, "Pasta a monitorar")
            if not d:
                self.monitorar.setChecked(False)
                return
            self.watcher.addPath(d)
            self.vigiadas = {p.name for p in Path(d).iterdir()}
            self.log.append(f"👁 Monitorando {d}")
        else:
            if self.watcher.directories():
                self.watcher.removePaths(self.watcher.directories())
            self.log.append("Monitoramento desligado")

    def _pasta_mudou(self, pasta):
        novos = [p for p in Path(pasta).iterdir()
                 if p.is_file() and p.name not in self.vigiadas and p.suffix != ".md"]
        self.vigiadas = {p.name for p in Path(pasta).iterdir()}
        if novos:
            self._converter([str(p) for p in novos])


def smoke_test_empacotado() -> int:
    """Converte uma planilha CSV temporária para validar o bundle sem abrir a GUI."""
    log = Path(tempfile.gettempdir()) / "conversor-md-smoke-test.log"
    log.unlink(missing_ok=True)

    def falhar(codigo: int, mensagem: str) -> int:
        log.write_text(mensagem, encoding="utf-8")
        return codigo

    try:
        with tempfile.TemporaryDirectory(prefix="conversor-md-smoke-") as temp:
            pasta = Path(temp)
            origem = pasta / "smoke.csv"
            origem.write_text("nome,valor\nAna,42\n", encoding="utf-8")
            resultado = converter_arquivo(origem, pasta / "saida", "markitdown", usar_cache=False)
            if not resultado.ok or resultado.destino is None:
                return falhar(1, f"Conversão falhou: {resultado.mensagem}")
            texto = resultado.destino.read_text(encoding="utf-8")
            if "Ana" not in texto or "42" not in texto:
                return falhar(2, f"Conteúdo inesperado: {texto!r}")
            return 0
    except Exception:
        return falhar(3, traceback.format_exc())


if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        sys.exit(smoke_test_empacotado())
    app = QApplication(sys.argv)
    j = Janela()
    j.show()
    sys.exit(app.exec())
