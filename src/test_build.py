import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from src import build


class BuildParsingTests(unittest.TestCase):
    def test_process_tools_uses_avaliacao_column(self):
        rows = [
            {
                "Ferramenta": "Codex",
                "Descrição": "Ferramenta de coding da OpenAI",
                "Link": "https://openai.com/codex",
                "Avaliação": ":star::star::star:",
            }
        ]

        html = build.process_tools(rows)

        self.assertIn("Recomendado", html)
        self.assertIn("rating-dot filled", html)

    def test_mcp_section_is_parsed_from_readme(self):
        readme = """
## Ferramentas

### MCP

| MCP | Descrição | Link | Avaliação |
| --- | --------- | ---- | --------- |
| Playwright MCP | Browser automation | https://github.com/microsoft/playwright-mcp | :hourglass: |
"""

        mcp_rows = build.parse_table(build.find_section(readme, "### MCP"))

        self.assertEqual(1, len(mcp_rows))
        self.assertEqual("Playwright MCP", mcp_rows[0]["MCP"])

    def test_plugins_section_is_parsed_from_readme(self):
        readme = """
## Ferramentas

### MCP

| MCP | Descrição | Link | Avaliação |
| --- | --------- | ---- | --------- |
| Playwright MCP | Browser automation | https://github.com/microsoft/playwright-mcp | :hourglass: |

### Plugins

| Plugin | Descrição | Link | Avaliação |
| ------ | --------- | ---- | --------- |
| Codex for Claude Code | Plugin da OpenAI | https://github.com/openai/codex-plugin-cc | :hourglass: |
"""

        plugin_rows = build.parse_table(build.find_section(readme, "### Plugins"))

        self.assertEqual(1, len(plugin_rows))
        self.assertEqual("Codex for Claude Code", plugin_rows[0]["Plugin"])

    def test_render_markdown_document_supports_fenced_code_blocks(self):
        markdown = """
## Exemplo

```bash
claude --dangerously-skip-permissions
```
""".strip()

        html = build.render_markdown_document(markdown)

        self.assertIn('<pre class="doc-code-block"><code class="language-bash">', html)
        self.assertIn("claude --dangerously-skip-permissions", html)
        self.assertIn("</code></pre>", html)

    def test_build_page_includes_context_navigation_cards(self):
        html = build.build_page("<section class=\"section\" id=\"purpose\"></section>", (29, 11, 4))

        self.assertIn("Tabela de contexto", html)
        self.assertIn("context-nav", html)
        self.assertIn('href="#purpose"', html)
        self.assertIn('href="#cli"', html)
        self.assertIn('href="#artigos"', html)
        self.assertIn('href="#conceitos"', html)

    def test_main_includes_plugins_in_generated_output_and_stats(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            (base / "README.md").write_text(
                """
## Ferramentas

### CLI

| Ferramenta | Descrição | Link | Avaliação |
| ---------- | --------- | ---- | --------- |
| Codex | CLI | https://openai.com/codex | :star::star::star: |

### IDE

| Ferramenta | Descrição | Link | Avaliação |
| ---------- | --------- | ---- | --------- |
| Cursor | IDE | https://cursor.com | :hourglass: |

### Ditado por voz

| Ferramenta | Descrição | Link | Avaliação |
| ---------- | --------- | ---- | --------- |
| Wispr Flow | Ditado | https://wisprflow.ai | :star::star::star::star::star: |

### Frameworks

| Ferramenta | Descrição | Link | Avaliação |
| ---------- | --------- | ---- | --------- |
| Superpowers | Framework | https://github.com/obra/superpowers | :star: |

### MCP

| MCP | Descrição | Link | Avaliação |
| --- | --------- | ---- | --------- |
| Playwright MCP | MCP | https://github.com/microsoft/playwright-mcp | :hourglass: |

### Plugins

| Plugin | Descrição | Link | Avaliação |
| ------ | --------- | ---- | --------- |
| Codex for Claude Code | Plugin | https://github.com/openai/codex-plugin-cc | :hourglass: |

### Skills

| Skill | Descrição | Link | Avaliação |
| ----- | --------- | ---- | --------- |
| Napkin | Skill | https://github.com/blader/napkin | :star: |

### Write

| Post | Link |
| ---- | ---- |
| Artigo | https://example.com/article |

### Video

| Post | Link |
| ---- | ---- |
| Video | https://example.com/video |

## Utilitários

| Ferramenta | Descrição | Link |
| ---------- | --------- | ---- |
| ADR | Template | https://example.com/adr |

## Cursos

- [Curso](https://example.com/course)
""".strip(),
                encoding="utf-8",
            )
            (base / "CONCEPTS.md").write_text("### RAG\nDescricao", encoding="utf-8")
            (base / "BOOKS.md").write_text(
                "| Livro | Autor | Link |\n| ----- | ----- | ---- |\n| Book | Author | https://example.com/book |",
                encoding="utf-8",
            )
            (base / "CLAUDE_TIPS.md").write_text(
                """
# CLAUDE_TIPS.md

## Tips

- [Tip 1](https://example.com/tip-1)

## Estrutura proposta para projetos que usam CLAUDE

- Use `.agents/` como fonte de verdade
""".strip(),
                encoding="utf-8",
            )
            (base / "docs").mkdir()
            (base / "docs" / "purpose.md").write_text(
                """
# Proposito

Repositorio aberto para compartilhar praticas, recursos e referencias sobre desenvolvimento de software com IA.
""".strip(),
                encoding="utf-8",
            )
            (base / "docs" / "shared-resources.md").write_text(
                """
# Recursos Compartilhados

## Skills

- `claude-project-setup`

## Instalar a skill

- `bash scripts/setup-agents.sh full`
""".strip(),
                encoding="utf-8",
            )

            stdout = io.StringIO()
            with patch.object(build, "__file__", str(base / "src" / "build.py")):
                with redirect_stdout(stdout):
                    build.main()

            html = (base / "index.html").read_text(encoding="utf-8")

            self.assertIn("Playwright MCP", html)
            self.assertIn('href="#ditado"', html)
            self.assertIn("Wispr Flow", html)
            self.assertIn("Codex for Claude Code", html)
            self.assertIn("Repositorio aberto para compartilhar praticas", html)
            self.assertIn("Recursos Compartilhados", html)
            self.assertIn("Tip 1", html)
            self.assertIn("7 ferramentas", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
