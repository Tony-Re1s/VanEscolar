"""1º acesso: criar a empresa (gestor). Só o essencial — vans, Pix e vencimento ficam para depois."""
import streamlit as st

from core import auth, planos as pl, repo
from core.fmt import data_br, hoje, so_digitos
from telas import _ui

u = st.session_state["usuario"]

st.title("Bem-vindo ao Turminha a Bordo")

if not u.get("filhos"):
    st.info("**É pai, mãe ou responsável?** Peça a quem cuida da van para cadastrar o seu e-mail "
            f"(**{u['email']}**) no aluno. **É motorista de uma van?** Peça ao gestor para cadastrar esse e-mail "
            "na sua van. Depois é só entrar de novo.", icon=":material/info:")

aberto = auth.cfg("cadastro_aberto", True)
permitidos = [e.strip().lower() for e in (auth.cfg("condutores_permitidos") or [])]
if not (aberto or u.get("admin") or u["email"] in permitidos):
    st.warning("O cadastro de novas empresas está fechado no momento. Fale com o administrador.")
    st.stop()

st.subheader("Criar minha empresa de transporte")
st.caption("Você vira o **gestor**: cadastra as vans, os motoristas, os alunos e cuida das mensalidades. "
           "Leva 30 segundos — o resto você completa depois.")
# link de parceiro ou Exclusivo: a indicação já vem marcada (o código fica guardado no aparelho e sobrevive ao login)
cod_link = _ui.indicacao_guardada()
ind_link = repo.empresa_por_codigo(cod_link) if cod_link else None
travado = bool(ind_link) and (ind_link.get("parceiro") or pl.eh_exclusivo(repo.empresa(ind_link["id"]) or {}, hoje()))
if travado:
    cfg_ind = pl.config("indicacao")
    presente = (f": ganhou <b>{int(cfg_ind.get('dias_degustacao') or 30)} dias do plano "
                f"{pl.catalogo().get(cfg_ind.get('plano_degustacao'), {}).get('nome', 'Pro')}</b> grátis"
                if cfg_ind.get("ativo") else "")
    st.markdown(f"<div class='ve-faixa'>🎁 Você foi indicado por <b>{_ui.esc(ind_link['nome'])}</b>{presente}.</div>",
                unsafe_allow_html=True)
with st.form("nova_empresa"):
    nome = st.text_input("Seu nome ou nome do transporte *", value=u.get("nome") or "")
    telefone = st.text_input("WhatsApp com DDD *", placeholder="(11) 99999-9999",
                             help="Para o suporte falar com você e para os avisos aos pais.")
    if travado:
        cod_ind = cod_link
    else:
        cod_ind = st.text_input("Código de indicação (opcional)", value=cod_link,
                                placeholder="Se um colega te indicou, digite o código dele",
                                help="Quem é indicado ganha uns dias de plano pago de presente.")
    dirige = st.checkbox("Eu também dirijo uma van", value=True,
                         help="Já cria a 'Van 1' com você de motorista. Dá para mudar em Vans e motoristas.")
    ok = st.form_submit_button("Criar", type="primary", width="stretch")

if ok:
    if not nome.strip():
        st.error("Preencha o nome.")
        st.stop()
    _d = so_digitos(telefone)
    if _d.startswith("55") and len(_d) in (12, 13):
        _d = _d[2:]
    if len(_d) not in (10, 11):
        st.error("Preencha o WhatsApp com DDD, por exemplo (11) 99999-9999.")
        st.stop()
    indicador = None
    if cod_ind.strip():
        indicador = repo.empresa_por_codigo(cod_ind)
        if not indicador:
            st.error("Código de indicação não encontrado. Confira com quem te indicou ou deixe em branco.")
            st.stop()
    nova = repo.criar_empresa(u["id"], u["email"], nome.strip(), telefone or None, dirige)
    presente = repo.aplicar_indicacao(nova["id"], indicador["id"], hoje()) if indicador else None
    if indicador:
        if presente:
            st.session_state["_boas_vindas_msg"] = (
                f"Indicação de {indicador['nome']} aplicada: plano {pl.catalogo()[presente[0]]['nome']} liberado "
                f"de graça até {data_br(presente[1])}! 🎉")
    deg = None
    if not presente:
        deg = repo.aplicar_degustacao_inicial(nova["id"], hoje())
        if deg and not st.session_state.get("_boas_vindas_msg"):
            st.session_state["_boas_vindas_msg"] = (f"Conta criada! Você ganhou {(deg[1] - hoje()).days} dias do plano "
                                                   f"{pl.catalogo()[deg[0]]['nome']} de graça, até {data_br(deg[1])}. 🎉")
    st.session_state.pop("_indicacao", None)
    st.session_state["_apagar_cookie_ind"] = True
    from core import avisos_admin
    _p = presente or deg
    avisos_admin.enviar_boas_vindas(nome.strip(), u["email"])
    avisos_admin.conta_nova(nome.strip(), u["email"], telefone or None, indicador["nome"] if indicador else None,
                            f"{pl.catalogo().get(_p[0], {}).get('nome', _p[0])} até {data_br(_p[1])}" if _p else None)
    auth.perfil(u)
    st.rerun()
