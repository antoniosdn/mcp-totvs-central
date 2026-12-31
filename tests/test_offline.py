"""Testes sem rede: python -m unittest discover -s tests"""
import json, sys, time, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server as s

SEC = {
    1: {"nome": "TOTVS Backoffice (Linha Protheus)", "pai": None, "caminho": ["TOTVS Backoffice (Linha Protheus)"]},
    2: {"nome": "Financeiro (SIGAFIN)", "pai": 1, "caminho": ["TOTVS Backoffice (Linha Protheus)", "Financeiro (SIGAFIN)"]},
    3: {"nome": "Financeiro - Contas a Pagar", "pai": 2, "caminho": ["TOTVS Backoffice (Linha Protheus)", "Financeiro (SIGAFIN)", "Financeiro - Contas a Pagar"]},
    4: {"nome": "Compras (SIGACOM)", "pai": 1, "caminho": ["TOTVS Backoffice (Linha Protheus)", "Compras (SIGACOM)"]},
    5: {"nome": "TOTVS Backoffice (Linha RM)", "pai": None, "caminho": ["TOTVS Backoffice (Linha RM)"]},
    6: {"nome": "Financeiro", "pai": 5, "caminho": ["TOTVS Backoffice (Linha RM)", "Financeiro"]},
    7: {"nome": "TOTVS ECM", "pai": None, "area": "TOTVS Fluig", "caminho": ["TOTVS ECM"]},
    8: {"nome": "TOTVS Manufatura (Linha Datasul)", "pai": None, "caminho": ["TOTVS Manufatura (Linha Datasul)"]},
    9: {"nome": "TOTVS Manufatura (Linha Protheus)", "pai": None, "caminho": ["TOTVS Manufatura (Linha Protheus)"]},
}
for _s in SEC.values():
    _s.setdefault("area", "Cross Segmentos")

def art(i, titulo, sec=3, corpo="<p>x</p>"):
    return {"id": i, "title": titulo, "section_id": sec, "body": corpo, "html_url": f"http://x/{i}"}

class Testes(unittest.TestCase):
    def setUp(self):
        s._secoes, s._secoes_em, s.LINHA_PADRAO = SEC, time.time(), ""

    def test_linha(self):
        self.assertEqual(set(s._secoes_da_linha("Protheus")), {1, 2, 3, 4, 9})
        self.assertEqual(set(s._secoes_da_linha("rm")), {5, 6})
        self.assertEqual(set(s._secoes_da_linha("Fluig")), {7})  # só a área cita o Fluig
        self.assertEqual(s._secoes_da_linha(""), SEC)
        self.assertEqual(set(s._secoes_do_modulo("Financeiro", "RM")), {6})
        self.assertEqual(set(s._secoes_do_modulo("SIGAPCP")), {9})  # código SIGA = Protheus
        self.assertEqual(s._secoes_do_modulo("SIGAPCP", "Datasul"), {})
        for q in ("Linha RM", "TOTVS RM"):
            self.assertEqual(s._linha_efetiva(q), "RM")

    def test_linha_padrao(self):
        s.LINHA_PADRAO = "Protheus"
        self.assertEqual(s._linha_efetiva(""), "Protheus")
        self.assertEqual(s._linha_efetiva("RM"), "RM")
        self.assertEqual(s._linha_efetiva("todas"), "")
        self.assertIn("linhas", json.loads(s.listar_secoes(linha="todas")))
        r = {"count": 1, "results": [art(1, "Baixa", sec=6)]}
        with mock.patch.object(s, "_get", return_value=r):
            d = json.loads(s.buscar_artigos("baixa", "Financeiro", linha="todas"))
        self.assertEqual((d["linha"], d["exibidos"]), ("todas", 1))

    def test_busca_por_linha(self):
        r = {"count": 2, "results": [art(1, "Baixa no RM", sec=6), art(2, "Baixa no Protheus")]}
        with mock.patch.object(s, "_get", return_value=r) as g:
            d = json.loads(s.buscar_artigos("baixa", linha="RM"))
            self.assertEqual([a["id"] for a in d["artigos"]], [1])
            self.assertEqual(g.call_args.kwargs["section"], "5,6")
            d = json.loads(s.buscar_artigos("baixa"))
            self.assertEqual(d["exibidos"], 2)
            self.assertIn("(Linha RM)", d["lista_para_usuario"])
            g.reset_mock()
            self.assertIn("linha nao encontrada", json.loads(s.buscar_artigos("baixa", linha="Xyz"))["erro"])
            g.assert_not_called()

    def test_linha_grande_vai_em_lotes(self):
        s._secoes = {i: {"nome": "X", "pai": None, "area": "", "caminho": ["Linha RM"]} for i in range(1, 201)}
        def responde(_, section, **k):
            i = int(section.split(",")[0])
            return {"count": 1, "results": [art(i, f"Boleto {i}", sec=i)]}
        with mock.patch.object(s, "_get", side_effect=responde) as g:
            d = json.loads(s.buscar_artigos("boleto", linha="RM"))
        self.assertEqual(g.call_count, 2)
        self.assertEqual(([a["id"] for a in d["artigos"]], d["total_na_central"]), ([1, 151], 2))

    def test_linha_passada_como_modulo(self):
        # Como na Central: há uma seção "fluig" em outra área e a linha citada em outra seção.
        s._secoes = {**SEC,
            10: {"nome": "fluig", "pai": None, "area": "Ciclo de Vida", "caminho": ["fluig"]},
            11: {"nome": "Linha Fluig", "pai": None, "area": "TOTVS Cloud", "caminho": ["Linha Fluig"]}}
        r = {"count": 1, "results": [art(1, "Processo", sec=7)]}
        with mock.patch.object(s, "_get", return_value=r) as g:
            for linha in ("", "Fluig", "todas"):
                d = json.loads(s.buscar_artigos("processo", "fluig", linha=linha))
                self.assertEqual((d["linha"], d["modulo"], d["exibidos"]), ("fluig", None, 1))
                self.assertIn("usado linha=fluig", d["aviso"])
                self.assertEqual(g.call_args.kwargs["section"], "7,10,11")
            # Módulo de verdade não muda, e a busca vazia sugere a linha.
            d = json.loads(s.buscar_artigos("processo", "Financeiro"))
            self.assertEqual((d["linha"], d["modulo"]), ("todas", "Financeiro"))
            self.assertIn("informe o produto em linha", d["aviso"])
        self.assertEqual(s._filtro("RM", "fluig")[:2], ("RM", "fluig"))  # linha explícita vence
        self.assertEqual(s._filtro("", "SIGAFIN"), ("Protheus", "SIGAFIN", ""))
        self.assertIn("modulos", json.loads(s.listar_secoes("fluig")))

    def test_lista_linhas(self):
        d = json.loads(s.listar_secoes())
        self.assertEqual(d["linhas"], ["Datasul", "Protheus", "RM"])
        self.assertEqual(d["areas"]["TOTVS Fluig"], ["TOTVS ECM"])
        self.assertEqual(json.loads(s.listar_secoes(linha="RM"))["modulos"],
                         {"TOTVS Backoffice (Linha RM)": ["Financeiro"]})

    def test_modulo_inclui_filhas_e_so_elas(self):
        self.assertEqual(set(s._secoes_do_modulo("sigafin")), {2, 3})
        self.assertEqual(set(s._secoes_do_modulo("contas a pagar")), {3})
        self.assertEqual(s._secoes_do_modulo("SIGAXYZ"), {})

    def test_html(self):
        t, img, vid = s._html_para_texto('<h2>Ambiente</h2><p>Protheus&nbsp;12.1.2410</p><ul><li>a</li></ul><img src="x"><script>ruim()</script><a href="https://t">l</a>')
        self.assertIn("- a", t); self.assertIn("l <https://t>", t); self.assertNotIn("ruim", t)
        self.assertEqual((img, vid), (1, 0))
        self.assertEqual(s._ambiente(t), "Protheus 12.1.2410")
        self.assertEqual(s._versoes({"label_names": ["P12.1.17"]}, t), ["12.1.17", "12.1.2410"])

    def test_dado_sensivel_nao_sai(self):
        with mock.patch.object(s, "_get") as g:
            for q in ("nota 12.345.678/0001-90", "a@b.com", "cpf 12345678901"):
                self.assertIn("erro", json.loads(s.buscar_artigos(q)))
            g.assert_not_called()

    def test_busca_dedupe_filtro_e_ordem(self):
        r = {"count": 5, "results": [art(1, "Outro assunto"), art(2, "FINA080 - Baixa"), art(3, "FINA080 – baixa"), art(4, "FINA080 RM", sec=99)]}
        with mock.patch.object(s, "_get", return_value=r) as g:
            d = json.loads(s.buscar_artigos("FINA080", "SIGAFIN"))
        self.assertEqual([a["id"] for a in d["artigos"]], [2])
        self.assertEqual(d["artigos"][0]["repetidos"], 1)
        self.assertEqual(g.call_args.kwargs["section"], "2,3")

    def test_palavra_pesa_e_aviso_sem_codigo(self):
        r = {"count": 2, "results": [art(1, "MATA103 filtro"), art(2, "Documento bloqueado", corpo="<p>MATA103</p>"), art(3, "MATA103 bloqueio")]}
        with mock.patch.object(s, "_get", return_value=r):
            d = json.loads(s.buscar_artigos("MATA103 bloqueio", "SIGAFIN"))
            self.assertEqual(d["artigos"][0]["id"], 3)
            d = json.loads(s.buscar_artigos("MV_NADA", "SIGAFIN"))
        self.assertIn("nenhum artigo cita MV_NADA", d["aviso"])

    def test_lista_pronta_e_instrucao(self):
        r = {"count": 2, "results": [
            art(7, "Cross Segmentos - Backoffice Linha Protheus - SIGAFIN - FINA050 - Incluir [PA]"),
            art(8, "MP - SIGAFIN - FINA050 - HELP X")]}
        r["results"][0]["html_url"] = "https://c/hc/pt-br/articles/7-Cross-Seg"
        with mock.patch.object(s, "_get", return_value=r):
            d = json.loads(s.buscar_artigos("FINA050", "SIGAFIN"))
        linhas = d["lista_para_usuario"].split("\n")
        self.assertEqual(linhas[0], "- [FINA050 - Incluir (PA)](https://c/hc/pt-br/articles/7) (id 7)")
        self.assertEqual(len(linhas), d["exibidos"])
        self.assertIn("lista_para_usuario", d["como_responder"])
        self.assertIn("lista_para_usuario", s.mcp.instructions)

    def _busca(self, texto, *arts):
        with mock.patch.object(s, "_get", return_value={"count": len(arts), "results": list(arts)}):
            return [a["id"] for a in json.loads(s.buscar_artigos(texto, "SIGAFIN"))["artigos"]]

    def test_mantem_artigo_sem_codigo_que_casa_com_o_resto(self):
        a = art(1, "Modos de inclusão de PA")
        b = art(2, "FINA050 - Help X")
        c = art(3, "Inclusão de cheque")
        self.assertEqual(set(self._busca("FINA050 inclusão PA", a, b, c)), {1, 2})
        # Só o código, ou código e uma palavra: continua exigindo o código.
        self.assertEqual(self._busca("FINA050", a, b), [2])
        self.assertEqual(self._busca("FINA050 inclusão", a, b), [2])

    def test_sigla_curta_pesa_como_palavra_inteira(self):
        self.assertEqual(self._busca("título PA", art(1, "Título parcelado"), art(2, "Título PA")), [2, 1])

    def test_variacoes_da_palavra(self):
        for grupo in ("incluir inclusao inclusoes incluido incluindo", "excluir exclusao excluido",
                      "baixar baixa baixas", "gerar geracao", "devolver devolucao devolvido",
                      "bloqueio bloqueado bloquear", "compensar compensacao", "emitir emissao",
                      "pagar pagamento pagamentos", "titulo titulos"):
            self.assertEqual(len({s._radical(p) for p in grupo.split()}), 1, grupo)
        self.assertNotEqual(s._radical("compensar"), s._radical("competencia"))
        self.assertEqual(self._busca("incluir PA", art(1, "Excluir PA"), art(2, "Inclusão de PA")), [2, 1])

    def test_falha_de_rede_vira_erro(self):
        with mock.patch.object(s, "_get", side_effect=s.CentralErro("fora do ar")):
            self.assertEqual(json.loads(s.buscar_artigos("x", "SIGAFIN"))["erro"], "fora do ar")
            self.assertEqual(json.loads(s.ler_artigo(1))["erro"], "fora do ar")

if __name__ == "__main__":
    unittest.main()
