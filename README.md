# mcp-totvs-central

Servidor [MCP](https://modelcontextprotocol.io) que permite a um agente de IA (Claude Code,
Claude Desktop e outros) consultar os artigos públicos da
[Central de Atendimento TOTVS](https://centraldeatendimento.totvs.com), de qualquer linha
de produto: **Protheus, RM, Datasul, Fluig, Winthor** e as demais.

Serve para tirar dúvida de processo, entender um help, conferir um parâmetro ou levantar
cenários antes de montar uma suíte de testes. O agente responde com a solução e com os links
dos artigos que a sustentam.

- **Ao vivo:** consulta a API pública de Help Center da Central; não copia a base.
- **Sem login:** não pede usuário, senha nem token.
- **Só leitura:** não altera nada na Central nem no seu ERP.

> Projeto independente, sem vínculo com a TOTVS. Os artigos pertencem à TOTVS e não são
> distribuídos aqui.

## Instalação

Requisitos: Python 3.12 e [uv](https://docs.astral.sh/uv/). O uv baixa o Python se faltar.

### macOS e Linux

```bash
git clone https://github.com/antoniosdn/mcp-totvs-central.git
cd mcp-totvs-central
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python -r requirements.txt
```

Para registrar no Claude Code, ainda dentro da pasta:

```bash
claude mcp add -s user totvs-central -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

### Windows

> Passos ainda não testados no Windows. Se algo falhar, abra uma
> [issue](https://github.com/antoniosdn/mcp-totvs-central/issues).

No PowerShell, instale o Git e o uv; depois, feche e abra o PowerShell de novo:

```powershell
winget install Git.Git
winget install astral-sh.uv
```

Baixe e prepare o projeto:

```powershell
git clone https://github.com/antoniosdn/mcp-totvs-central.git
cd mcp-totvs-central
uv venv -p 3.12 .venv
uv pip install -p .venv\Scripts\python.exe -r requirements.txt
```

Registre no Claude Code, ainda dentro da pasta:

```powershell
claude mcp add -s user totvs-central -- "$PWD\.venv\Scripts\python.exe" "$PWD\server.py"
```

### Conferir

`claude mcp list` deve mostrar o `totvs-central` conectado. Abra uma sessão nova para usar. Não
mova nem apague a pasta depois: o registro aponta para ela.

### Outros clientes MCP

Use os caminhos completos na configuração do cliente:

```json
{
  "mcpServers": {
    "totvs-central": {
      "command": "/caminho/mcp-totvs-central/.venv/bin/python",
      "args": ["/caminho/mcp-totvs-central/server.py"]
    }
  }
}
```

No Windows, o Python fica em `.venv\\Scripts\\python.exe`, e as barras do caminho vão duplicadas:
`"C:\\caminho\\mcp-totvs-central\\.venv\\Scripts\\python.exe"`.

## Como usar

Pergunte normalmente e cite a Central. Por exemplo:

- "Consulte a Central: como faço a inclusão de um título PA no financeiro?"
- "O que causa o help NOTPAMOV na baixa a pagar?"
- "Me explica o Novo Fluxo de Compras, de forma curta."
- "Na linha RM, como parametrizo o boleto?"
- "Levante na Central os bloqueios do MATA103 para eu montar os testes."

### Ferramentas

O agente escolhe sozinho qual usar:

| Ferramenta | Para que serve |
|---|---|
| `buscar_artigos(texto, modulo, limite, linha)` | Acha artigos por rotina, parâmetro, help ou processo |
| `ler_artigo(id)` | Traz o texto do artigo, com ambiente, versões citadas e link |
| `listar_secoes(modulo, linha)` | Lista os assuntos de um módulo; só com a linha, lista os módulos; sem nada, lista as linhas |

`linha` é o produto: `Protheus`, `RM`, `Datasul`, `Fluig`, `Winthor`, `Logix`, `Consinco` etc. Sem
ela, a busca traz todas as linhas, a não ser que haja uma padrão (veja
[Configuração](#configuração)); `todas` ignora a padrão.

`modulo` aceita o código (`SIGACOM`, `SIGAFIN`) ou o nome de uma seção
(`Financeiro - Contas a Pagar`). Informar o módulo melhora bastante a busca. Um
código SIGA já define a linha Protheus.

## Exemplo real

**Pergunta:** como se faz a inclusão de um título PA (pagamento antecipado) no financeiro?

**Chamadas do agente:**

```text
buscar_artigos(texto="modos de inclusão de PA", modulo="SIGAFIN", limite=5)
ler_artigo(id=56892742132499)
```

**Resposta (resumida):**

> No Contas a Pagar (`FINA050`), as perguntas do **F12** definem como o PA é gerado:
>
> | Pagamento | Cheque p/ adiantamento | Mov. banc. sem cheque | Movimento na SE5 (`E5_TIPODOC`) |
> |---|---|---|---|
> | Dinheiro | Não | Sim | `PA`, já na inclusão |
> | Cheque | Sim | Não | `BA` na inclusão e `CH` depois de liberar o cheque |
> | CNAB | Não | Não | Nenhum na inclusão; `PA` no retorno do CNAB ou na baixa automática |
>
> Depois, inclua o título com tipo `PA` e informe o banco. Se o banco estiver no parâmetro
> `MV_CARTEIR`, o movimento é gerado mesmo com Não/Não.
>
> **Artigos encontrados**
>
> Lidos
> - [Quais os modos de inclusão de PA](https://centraldeatendimento.totvs.com/hc/pt-br/articles/56892742132499)
>
> Não lidos, sobre o assunto
> - [FINA080 - Comportamento padrão na baixa de Pagamento Antecipado](https://centraldeatendimento.totvs.com/hc/pt-br/articles/56862754773395)
> - [FINA050 - Help: FA050DELPA](https://centraldeatendimento.totvs.com/hc/pt-br/articles/56892695875091)
>
> Outros 2 ficaram de fora por não tratarem da pergunta.

O servidor orienta o agente a usar esse formato: solução, artigos lidos, não lidos sobre o
assunto e a contagem do resto. É orientação; o MCP não consegue obrigar o agente.

## Limites

- **Confirme antes de usar como resultado esperado de teste.** O artigo sugere o cenário; quem
  confirma é o fonte e o dicionário do seu ambiente.
- **Versão:** a data de edição pode ser só da migração da Central. Vale a versão citada no texto.
- **Imagens e vídeos** não são transcritos. O artigo avisa e traz o link.
- **TDN** não entra: bloqueia leitura automática.
- **Busca aproximada:** é a da própria Central; o servidor só reordena e filtra o que ela
  devolve. Poucas palavras funcionam melhor que uma frase. Se o artigo esperado não aparecer,
  aumente o `limite` ou tire o código da rotina do texto.

## Privacidade

O texto da busca vai para a Central da TOTVS. Não envie nome de cliente nem dado real. Texto
que pareça conter e-mail, CPF ou CNPJ é recusado antes do envio.

## Configuração

Variáveis de ambiente, todas opcionais:

| Variável | Uso | Padrão |
|---|---|---|
| `TOTVS_CENTRAL_BASE` | Endereço da API | `https://centraldeatendimento.totvs.com/api/v2/help_center` |
| `TOTVS_CENTRAL_CACHE` | Cache da lista de seções | `~/.cache/mcp-totvs-central/secoes.json` |
| `TOTVS_CENTRAL_LINHA` | Linha usada quando a chamada não informa uma | todas |

A lista de seções fica em cache por 7 dias; apague o arquivo para refazer. As respostas ficam
em memória por 1 hora.

## Testes

Rodam sem internet:

```bash
.venv/bin/python -m unittest discover -s tests
```

No Windows, use `.venv\Scripts\python.exe` no lugar de `.venv/bin/python`.

## Licença

[MIT](LICENSE). Vale para o código deste projeto; os artigos consultados pertencem à TOTVS.
