"""Linha de comando para testar o serviço sem o site.

Exemplos:
  guiaastral cidades "Ribeirão Pre"
  guiaastral gerar --nome "Maria Silva" --data 1990-05-21 --hora 08:15 --cidade "Belo Horizonte" --saida maria.pdf
  guiaastral gerar --nome "Teste" --data 1990-05-21 --lat -19.92 --lng -43.94 --fuso America/Sao_Paulo \\
                   --nome-cidade "Belo Horizonte" --saida teste.pdf
  guiaastral textos            # mostra quais textos ainda faltam escrever
  guiaastral textos --sinastria --listar   # o mesmo, para os textos da sinastria
  guiaastral sinastria --nome "Ana Souza" --data 1990-05-21 --hora 08:15 --cidade "Recife" \\
                       --nome2 "Bruno Lima" --data2 1988-11-02 --cidade2 "Belo Horizonte" --saida casal.pdf
  guiaastral revolucao --nome "Ana Souza" --data 1990-05-21 --hora 08:15 --cidade "Recife" \\
                       --ano 2027 --cidade-aniversario "São Paulo" --saida revolucao.pdf
  guiaastral textos --revolucao --listar   # textos da revolução solar que faltam
  guiaastral previsoes --nome "Ana Souza" --data 1990-05-21 --hora 08:15 --cidade "Recife" \\
                       --ano 2027 --saida previsoes.pdf
  guiaastral textos --previsoes --listar   # textos das previsões do ano que faltam
  guiaastral dinheiro --nome "Ana Souza" --data 1990-05-21 --hora 08:15 --cidade "Recife" --saida dinheiro.pdf
  guiaastral textos --dinheiro --listar    # textos do mapa do dinheiro que faltam
  guiaastral sexualidade --nome "Ana Souza" --data 1990-05-21 --hora 08:15 --cidade "Recife" --saida sexualidade.pdf
  guiaastral textos --sexualidade --listar # textos do mapa da sexualidade que faltam
  guiaastral tarot --nome "Ana Souza" --tema amor --pergunta "O que fazer?" --saida tarot.pdf
  guiaastral textos --tarot --listar       # textos do tarot que faltam
  guiaastral diario --signo leao   # horóscopo e energias de hoje, no terminal
  guiaastral diario-teste --para voce@email.com --signo leao   # manda o email do horóscopo (precisa do env carregado)
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .calculo import DadosNascimento, calcular_mapa
from .cidades import Cidade, buscar_cidades
from .config import Config
from .diario import hoje, montar_diario
from .email_brevo import enviar_email, html_email_cliente
from .pdf import (
    gerar_pdf,
    gerar_pdf_dinheiro,
    gerar_pdf_previsoes,
    gerar_pdf_revolucao,
    gerar_pdf_sexualidade,
    gerar_pdf_sinastria,
    gerar_pdf_tarot,
    montar_html_tarot,
    montar_html,
    montar_html_dinheiro,
    montar_html_previsoes,
    montar_html_revolucao,
    montar_html_sexualidade,
    montar_html_sinastria,
)
from .dinheiro import calcular_dinheiro, chaves_dinheiro
from .previsoes import calcular_previsoes, chaves_previsoes, data_curta
from .revolucao import calcular_revolucao, chaves_revolucao
from .sexualidade import calcular_sexualidade, chaves_sexualidade
from .sinastria import calcular_sinastria, chaves_sinastria
from .tarot import TEMAS, chaves_tarot, sortear
from .textos import Textos, todas_as_chaves


def _cmd_cidades(args, config: Config) -> None:
    for c in buscar_cidades(args.texto, config.geonames_usuario, args.pais):
        print(f"{c.geonames_id:>9}  {c.descricao}  ({c.lat:.4f}, {c.lng:.4f}, {c.fuso})")


def _cmd_gerar(args, config: Config) -> None:
    if args.lat is not None:
        cidade = Cidade(0, args.nome_cidade or "", "", "", args.lat, args.lng, args.fuso)
    else:
        encontradas = buscar_cidades(args.cidade, config.geonames_usuario, args.pais)
        if not encontradas:
            sys.exit(f"Cidade não encontrada: {args.cidade}")
        cidade = encontradas[0]
        print(f"Cidade: {cidade.descricao} ({cidade.fuso})")
    hora = minuto = None
    if args.hora:
        hora, minuto = (int(x) for x in args.hora.split(":"))
    dados = DadosNascimento(args.nome, date.fromisoformat(args.data), hora, minuto, cidade)
    mapa = calcular_mapa(dados)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html(mapa, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf(mapa, textos, marca))
    print(f"Arquivo gerado: {saida}")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados neste mapa.")


def _cidade(nome: str, pais: str, config: Config) -> Cidade:
    encontradas = buscar_cidades(nome, config.geonames_usuario, pais)
    if not encontradas:
        sys.exit(f"Cidade não encontrada: {nome}")
    print(f"Cidade: {encontradas[0].descricao} ({encontradas[0].fuso})")
    return encontradas[0]


def _pessoa(nome: str, data: str, hora_txt: str | None, cidade: Cidade) -> DadosNascimento:
    hora = minuto = None
    if hora_txt:
        hora, minuto = (int(x) for x in hora_txt.split(":"))
    return DadosNascimento(nome, date.fromisoformat(data), hora, minuto, cidade)


def _cmd_sinastria(args, config: Config) -> None:
    p1 = _pessoa(args.nome, args.data, args.hora, _cidade(args.cidade, args.pais, config))
    p2 = _pessoa(args.nome2, args.data2, args.hora2, _cidade(args.cidade2, args.pais, config))
    sinastria = calcular_sinastria(p1, p2)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html_sinastria(sinastria, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf_sinastria(sinastria, textos, marca))
    print(f"Arquivo gerado: {saida}")
    for a in sinastria.areas:
        print(f"  {a.nome}: {a.rotulo} ({a.nota})")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados nesta sinastria.")


def _cmd_revolucao(args, config: Config) -> None:
    pessoa = _pessoa(args.nome, args.data, args.hora, _cidade(args.cidade, args.pais, config))
    aniversario = _cidade(args.cidade_aniversario, args.pais, config) if args.cidade_aniversario else pessoa.cidade
    revolucao = calcular_revolucao(pessoa, args.ano, aniversario)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html_revolucao(revolucao, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf_revolucao(revolucao, textos, marca))
    print(f"Arquivo gerado: {saida}")
    print(f"Momento: {revolucao.momento_extenso} · Ascendente do ano: {revolucao.ascendente.signo}")
    for a in revolucao.areas:
        print(f"  {a.nome}: {', '.join(p.nome for p in a.planetas)}")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados nesta revolução.")


def _cmd_previsoes(args, config: Config) -> None:
    pessoa = _pessoa(args.nome, args.data, args.hora, _cidade(args.cidade, args.pais, config))
    previsoes = calcular_previsoes(pessoa, args.ano)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html_previsoes(previsoes, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf_previsoes(previsoes, textos, marca))
    print(f"Arquivo gerado: {saida}")
    for t in previsoes.transitos:
        periodos = ", ".join(f"{data_curta(x.inicio)} a {data_curta(x.fim)}" for x in t.periodos)
        print(f"  {t.titulo} ({t.aspecto}): {periodos}")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados nestas previsões.")


def _cmd_dinheiro(args, config: Config) -> None:
    pessoa = _pessoa(args.nome, args.data, args.hora, _cidade(args.cidade, args.pais, config))
    dinheiro = calcular_dinheiro(pessoa)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html_dinheiro(dinheiro, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf_dinheiro(dinheiro, textos, marca))
    print(f"Arquivo gerado: {saida}")
    print(f"{dinheiro.nome_perfil} · Regente da casa 2: {dinheiro.regente_casa2.nome} na casa {dinheiro.regente_casa2.casa}")
    for c in dinheiro.caminhos:
        print(f"  {c.nome}: {c.intensidade}")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados neste mapa do dinheiro.")


def _cmd_sexualidade(args, config: Config) -> None:
    pessoa = _pessoa(args.nome, args.data, args.hora, _cidade(args.cidade, args.pais, config))
    sexualidade = calcular_sexualidade(pessoa)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html_sexualidade(sexualidade, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf_sexualidade(sexualidade, textos, marca))
    print(f"Arquivo gerado: {saida}")
    print(f"{sexualidade.nome_perfil} · {sexualidade.nome_venus_marte}")
    for i in sexualidade.ingredientes:
        print(f"  {i.nome}: {i.intensidade}")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados neste mapa da sexualidade.")


def _cmd_tarot(args, config: Config) -> None:
    from datetime import datetime

    semente = args.semente or datetime.now().isoformat()
    tiragem = sortear(args.nome, args.tema, args.pergunta, semente)
    textos = Textos(args.textos or config.pasta_textos, mostrar_faltantes=args.mostrar_faltantes)
    marca = Path(args.marca) if args.marca else config.pasta_marca
    saida = Path(args.saida)
    if saida.suffix == ".html":
        saida.write_text(montar_html_tarot(tiragem, textos, marca), encoding="utf-8")
    else:
        saida.write_bytes(gerar_pdf_tarot(tiragem, textos, marca))
    print(f"Arquivo gerado: {saida}")
    for c in tiragem.cartas:
        print(f"  {c.ordem}. {c.titulo}: {c.carta.nome}")
    if textos.faltantes:
        print(f"{len(textos.faltantes)} textos ainda não escritos foram usados nesta tiragem.")


def _cmd_textos(args, config: Config) -> None:
    pasta = Path(args.textos or config.pasta_textos)
    if args.tarot:
        chaves = chaves_tarot()
    elif args.sexualidade:
        chaves = chaves_sexualidade()
    elif args.dinheiro:
        chaves = chaves_dinheiro()
    elif args.previsoes:
        chaves = chaves_previsoes()
    elif args.revolucao:
        chaves = chaves_revolucao()
    else:
        chaves = chaves_sinastria() if args.sinastria else todas_as_chaves()
    faltando = [c for c in chaves if not (pasta / f"{c}.md").is_file()]
    print(f"Pasta: {pasta}")
    print(f"{len(chaves) - len(faltando)} de {len(chaves)} textos escritos.")
    if args.listar:
        for c in faltando:
            print(f"  falta: {c}")


def _cmd_teste_email(args, config: Config) -> None:
    """Gera um mapa de exemplo e envia pela Brevo, para conferir a configuração."""
    cidade = Cidade(0, "Belo Horizonte, MG, Brasil", "", "", -19.92083, -43.93778, "America/Sao_Paulo")
    dados = DadosNascimento("Mapa de Teste", date(1990, 5, 21), 8, 15, cidade)
    pdf = gerar_pdf(calcular_mapa(dados), Textos(config.pasta_textos), config.pasta_marca)
    msg_id = enviar_email(
        config.brevo_chave_api,
        (config.nome_remetente, config.email_remetente),
        ("Teste", args.para),
        "Teste do GuiaAstral ✨",
        html_email_cliente("Teste", dados.nome, f"{config.url_publica}/marca/logo.png" if config.url_publica else None),
        anexo=("Mapa Astral - Teste.pdf", pdf),
    )
    print(f"Email enviado para {args.para} (id Brevo: {msg_id}). Confira a caixa de entrada e o spam.")


def _cmd_diario_teste(args, config: Config) -> None:
    from .diario import CacheDiario
    from .inscritos import enviar_teste

    enviar_teste(config, CacheDiario(Path(config.pasta_textos)), args.para, args.nome, args.signo)
    print(f"Email do horóscopo ({args.signo}) enviado para {args.para}. Confira a caixa de entrada e o spam.")


def _cmd_diario(args, config: Config) -> None:
    dia = date.fromisoformat(args.data) if args.data else hoje()
    r = montar_diario(dia, Path(args.textos or config.pasta_textos))
    lua = r["lua"]
    print(f"{r['dia_semana'].capitalize()}, {r['data_extenso']}")
    print(f"Lua em {lua['signo']} · {lua['fase']} ({lua['iluminacao']}% iluminada)")
    if lua["fase_exata"]:
        print(f"  {lua['fase_exata']['nome']} às {lua['fase_exata']['hora']}")
    if lua["ingresso"]:
        print(f"  A Lua passa de {lua['ingresso']['de']} para {lua['ingresso']['para']} às {lua['ingresso']['hora']}")
    print(f"Dica da fase: {lua['dica']}")
    print(f"Reflexão: {r['reflexao']}")
    print(f"Número da sorte: {r['numero']['numero']} · {r['numero']['texto']}")
    for rotulo, cor in (("Cor da semana", r["cor_semana"]), ("Cor do mês", r["cor_mes"])):
        print(f"{rotulo}: {cor['nome']} {cor['hex']} · {cor['texto']}")
    for s in r["signos"]:
        if args.signo and s["chave"] != args.signo:
            continue
        print(f"\n== {s['nome']} (Lua na casa {s['casa_lua']}: {s['tema_dia']}) · número {s['numero_sorte']} · cor {s['cor']}")
        for campo in ("geral", "amor", "trabalho", "conselho"):
            print(f"  {campo}: {s[campo]}")
        for d in s["destaques"]:
            print(f"  destaque: {d}")
    if r["textos_faltando"]:
        print(f"\nTextos que faltam na pasta: {', '.join(r['textos_faltando'])}")


def main(argv: list[str] | None = None) -> None:
    config = Config.do_ambiente()
    p = argparse.ArgumentParser(prog="guiaastral", description="Ferramentas do serviço GuiaAstral")
    sub = p.add_subparsers(dest="comando", required=True)

    c = sub.add_parser("cidades", help="buscar cidades no GeoNames")
    c.add_argument("texto")
    c.add_argument("--pais", default="", help="código do país, ex.: BR")
    c.set_defaults(func=_cmd_cidades)

    g = sub.add_parser("gerar", help="gerar um PDF de mapa astral")
    g.add_argument("--nome", required=True)
    g.add_argument("--data", required=True, help="AAAA-MM-DD")
    g.add_argument("--hora", help="HH:MM (deixe de fora se for desconhecida)")
    g.add_argument("--cidade", help="nome da cidade (busca no GeoNames)")
    g.add_argument("--pais", default="")
    g.add_argument("--lat", type=float)
    g.add_argument("--lng", type=float)
    g.add_argument("--fuso", help="ex.: America/Sao_Paulo")
    g.add_argument("--nome-cidade", help="nome da cidade quando usar --lat/--lng")
    g.add_argument("--textos", help="pasta dos textos de interpretação")
    g.add_argument("--marca", help="pasta com logo.png")
    g.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    g.add_argument("--saida", default="mapa.pdf", help="arquivo .pdf ou .html")
    g.set_defaults(func=_cmd_gerar)

    t = sub.add_parser("textos", help="ver quantos textos já foram escritos")
    t.add_argument("--textos", help="pasta dos textos")
    t.add_argument("--listar", action="store_true", help="listar os que faltam")
    t.add_argument("--sinastria", action="store_true", help="ver os textos da sinastria")
    t.add_argument("--revolucao", action="store_true", help="ver os textos da revolução solar")
    t.add_argument("--previsoes", action="store_true", help="ver os textos das previsões do ano")
    t.add_argument("--dinheiro", action="store_true", help="ver os textos do mapa do dinheiro")
    t.add_argument("--sexualidade", action="store_true", help="ver os textos do mapa da sexualidade")
    t.add_argument("--tarot", action="store_true", help="ver os textos da tiragem de tarot")
    t.set_defaults(func=_cmd_textos)

    s = sub.add_parser("sinastria", help="gerar um PDF de sinastria (duas pessoas)")
    s.add_argument("--nome", required=True)
    s.add_argument("--data", required=True, help="AAAA-MM-DD")
    s.add_argument("--hora", help="HH:MM (deixe de fora se for desconhecida)")
    s.add_argument("--cidade", required=True)
    s.add_argument("--nome2", required=True)
    s.add_argument("--data2", required=True)
    s.add_argument("--hora2")
    s.add_argument("--cidade2", required=True)
    s.add_argument("--pais", default="")
    s.add_argument("--textos", help="pasta dos textos de interpretação")
    s.add_argument("--marca", help="pasta com logo.png")
    s.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    s.add_argument("--saida", default="sinastria.pdf", help="arquivo .pdf ou .html")
    s.set_defaults(func=_cmd_sinastria)

    r = sub.add_parser("revolucao", help="gerar um PDF de revolução solar")
    r.add_argument("--nome", required=True)
    r.add_argument("--data", required=True, help="AAAA-MM-DD")
    r.add_argument("--hora", required=True, help="HH:MM (obrigatória na revolução solar)")
    r.add_argument("--cidade", required=True, help="cidade de nascimento")
    r.add_argument("--ano", required=True, type=int, help="ano do aniversário")
    r.add_argument("--cidade-aniversario", help="onde a pessoa vai estar no aniversário (padrão: a de nascimento)")
    r.add_argument("--pais", default="")
    r.add_argument("--textos", help="pasta dos textos de interpretação")
    r.add_argument("--marca", help="pasta com logo.png")
    r.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    r.add_argument("--saida", default="revolucao.pdf", help="arquivo .pdf ou .html")
    r.set_defaults(func=_cmd_revolucao)

    v = sub.add_parser("previsoes", help="gerar um PDF de previsões do ano")
    v.add_argument("--nome", required=True)
    v.add_argument("--data", required=True, help="AAAA-MM-DD")
    v.add_argument("--hora", help="HH:MM (deixe de fora se for desconhecida)")
    v.add_argument("--cidade", required=True, help="cidade de nascimento")
    v.add_argument("--ano", required=True, type=int, help="ano das previsões (janeiro a dezembro)")
    v.add_argument("--pais", default="")
    v.add_argument("--textos", help="pasta dos textos de interpretação")
    v.add_argument("--marca", help="pasta com logo.png")
    v.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    v.add_argument("--saida", default="previsoes.pdf", help="arquivo .pdf ou .html")
    v.set_defaults(func=_cmd_previsoes)

    g = sub.add_parser("dinheiro", help="gerar um PDF do mapa do dinheiro")
    g.add_argument("--nome", required=True)
    g.add_argument("--data", required=True, help="AAAA-MM-DD")
    g.add_argument("--hora", required=True, help="HH:MM (obrigatória no mapa do dinheiro)")
    g.add_argument("--cidade", required=True, help="cidade de nascimento")
    g.add_argument("--pais", default="")
    g.add_argument("--textos", help="pasta dos textos de interpretação")
    g.add_argument("--marca", help="pasta com logo.png")
    g.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    g.add_argument("--saida", default="dinheiro.pdf", help="arquivo .pdf ou .html")
    g.set_defaults(func=_cmd_dinheiro)

    x = sub.add_parser("sexualidade", help="gerar um PDF do mapa da sexualidade (18+)")
    x.add_argument("--nome", required=True)
    x.add_argument("--data", required=True, help="AAAA-MM-DD")
    x.add_argument("--hora", required=True, help="HH:MM (obrigatória no mapa da sexualidade)")
    x.add_argument("--cidade", required=True, help="cidade de nascimento")
    x.add_argument("--pais", default="")
    x.add_argument("--textos", help="pasta dos textos de interpretação")
    x.add_argument("--marca", help="pasta com logo.png")
    x.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    x.add_argument("--saida", default="sexualidade.pdf", help="arquivo .pdf ou .html")
    x.set_defaults(func=_cmd_sexualidade)

    tr = sub.add_parser("tarot", help="gerar um PDF de tiragem de tarot (5 cartas)")
    tr.add_argument("--nome", required=True)
    tr.add_argument("--tema", choices=list(TEMAS), default="geral")
    tr.add_argument("--pergunta", default="")
    tr.add_argument("--semente", help="mesma semente = mesmas cartas (padrão: sorteio novo)")
    tr.add_argument("--textos", help="pasta dos textos de interpretação")
    tr.add_argument("--marca", help="pasta com logo.png")
    tr.add_argument("--mostrar-faltantes", action="store_true", help="marcar no PDF os textos que faltam")
    tr.add_argument("--saida", default="tarot.pdf", help="arquivo .pdf ou .html")
    tr.set_defaults(func=_cmd_tarot)

    e = sub.add_parser("teste-email", help="enviar um mapa de exemplo por email (testa a Brevo)")
    e.add_argument("--para", required=True, help="seu email")
    e.set_defaults(func=_cmd_teste_email)

    d = sub.add_parser("diario", help="ver o horóscopo e as energias de um dia")
    d.add_argument("--data", help="AAAA-MM-DD (padrão: hoje, horário de Brasília)")
    d.add_argument("--signo", help="ex.: leao (padrão: todos)")
    d.add_argument("--textos", help="pasta dos textos")
    d.set_defaults(func=_cmd_diario)

    dt = sub.add_parser("diario-teste", help="enviar por email o horóscopo de hoje (testa o Receba todo dia)")
    dt.add_argument("--para", required=True, help="seu email")
    dt.add_argument("--signo", default="leao", help="ex.: leao")
    dt.add_argument("--nome", default="Teste")
    dt.set_defaults(func=_cmd_diario_teste)

    args = p.parse_args(argv)
    if args.comando == "gerar" and args.lat is None and not args.cidade:
        p.error("informe --cidade, ou --lat, --lng e --fuso")
    if args.comando == "gerar" and args.lat is not None and (args.lng is None or not args.fuso):
        p.error("com --lat, informe também --lng e --fuso")
    args.func(args, config)


if __name__ == "__main__":
    main()
