# Relatório de testes — Conversor para Markdown

**Data:** 19/12/2026
**Versão da extensão:** 0.2.1
**Resultado da verificação final:** 6/6 testes Node, 6/6 testes Python e 3/3 testes E2E Chromium (2 da extensão e 1 do HTML standalone) passaram. Os builds Windows onedir e onefile também passaram seus smoke tests no GitHub Actions.

## Problemas identificados e correções

### Host nativo não encontrado em perfil Chromium customizado

O teste iniciou Chromium com um `--user-data-dir` temporário, mas o instalador registrava o host Native Messaging no diretório padrão. O instalador agora aceita `--chromium-user-data-dir`, permitindo registrar o manifesto no perfil efetivamente usado. O E2E instalou o host nesse perfil, confirmou o estado “app desktop conectado”, converteu um arquivo TXT pelo host e baixou o resultado `.md`.

### Sugestão e notificação de download

O Chromium/Playwright salva o download em um caminho interno sem sufixo, embora o servidor e o navegador informem `application/pdf`. A extensão antes dependia apenas da extensão do caminho e não sugeria a conversão nesses casos. Agora prioriza uma extensão reconhecida e usa o MIME como fallback, normalizando parâmetros e limitando os formatos sugeríveis. O listener retorna a Promise do processamento, registra falhas e tenta uma notificação sem botões quando o navegador não aceita botões. O E2E confirmou a criação bem-sucedida de uma notificação para o download PDF sem sufixo.

## Suíte final reproduzível

Executada na raiz do projeto, em Chromium sob Xvfb:

| Comando | Resultado |
|---|---|
| `cd extension && npm test` | 6 testes Node passaram; 0 falhas. |
| `PYTHONPATH=src python3 -m unittest discover -s tests -v` | 6 testes Python passaram; 0 falhas. |
| `xvfb-run -a python3 tests/browser/test_extension_notification.py` | Passou: download PDF com MIME `application/pdf`, caminho temporário sem sufixo e criação de notificação. |
| `xvfb-run -a python3 tests/browser/test_native_messaging.py` | Passou: registro em perfil Chromium customizado, conexão ao host, conversão TXT e download do Markdown. |
| `xvfb-run -a python3 tests/browser/test_standalone_html.py` | Passou via `file://`, sem requests externos: converte TXT, CSV, JSON, HTML, DOCX e XLSX; valida o conteúdo e baixa `.md`. |

Os dois testes E2E também reconhecem Chromium instalado no sistema. Para rodá-los em outra máquina, instale Playwright e Chromium; em Linux sem display, use `xvfb-run` (ou configure um display gráfico).

## Testes de uso complementares

Além da suíte final acima, os retestes de uso executados nesta tarefa cobriram sete conversões pela extensão (TXT, CSV, JSON, HTML, DOCX, XLSX e PDF), conversões offline de DOCX/PDF com acesso HTTP/HTTPS bloqueado, Native Messaging com conversão DOCX, e conversão em lote pelo aplicativo desktop de TXT, CSV, DOCX, XLSX e PDF. Os Markdown resultantes foram conferidos. A interface Qt foi executada em backend offscreen.

## Executável Windows e artefatos

O workflow `Windows executable` concluiu com sucesso no GitHub Actions (run [50549292794](https://github.com/ettoremari/conversor-md/actions/runs/50549292794), commit `5124b18`). Os builds onedir e onefile executaram `--smoke-test` no runner Windows e passaram; o teste usa MarkItDown para converter um CSV e validar o Markdown gerado. A coleta explícita dos dados do pacote Magika inclui o modelo `standard_v3_3` necessário em runtime. A opção `--collect-data` está documentada na [referência oficial do PyInstaller](https://pyinstaller.org/en/stable/usage.html).

Foram baixados e verificados o executável onefile, o ZIP onedir, o HTML standalone, a licença, os avisos de terceiros e `SHA256SUMS.txt`; todas as somas listadas passaram em `sha256sum -c`. O HTML do pacote Windows corresponde ao HTML versionado (considerando a conversão normal de LF para CRLF no checkout Windows). O executável **não tem assinatura digital Authenticode**.

## Limites conhecidos

A execução offscreen valida a lógica e os arquivos gerados, mas não a aparência do desktop, diálogos nativos, arrastar e soltar ou monitoramento de pasta. Firefox e Edge não foram cobertos pelos testes automatizados.

Os arquivos de teste são sintéticos. A economia de tokens ainda não foi quantificada; isso exige comparar documentos representativos com o tokenizer do modelo-alvo. Selecionar `.md` como entrada ainda pode produzir um nome como `nota.md.md`, porque o padrão acrescenta `.md` ao nome original.

## Execução e instalação

Consulte o [README](README.md) para instalação e comandos de teste. As bibliotecas de navegador usadas pela extensão estão incluídas em `extension/vendor/`; não inclua `node_modules/` ao distribuir o projeto. Em Chromium com `--user-data-dir` personalizado, passe o mesmo caminho ao instalador:

```sh
python native_host/install.py --chrome-id <ID_DA_EXTENSAO> --chromium-user-data-dir /caminho/do/perfil
```

A documentação oficial do [Chrome Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) descreve os locais padrão dos manifestos e o protocolo de comunicação. O teste deste projeto cobre adicionalmente o perfil customizado usado pelo Chromium no E2E.
