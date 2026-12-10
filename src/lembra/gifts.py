# SPDX-License-Identifier: GPL-3.0-only
"""Dicas de presente e ideias para o dia, geradas no próprio aparelho.

Nada sai do computador. O gênero é só uma sugestão a partir do primeiro nome, com
regras do português e uma lista de nomes comuns; quem usa pode corrigir ou deixar
"não informar". Ele muda o tratamento (querida/querido) e poucos itens; a maior parte
das ideias serve para qualquer pessoa.
"""
import random
import unicodedata
from dataclasses import dataclass

GENDERS = {"f": "Ela", "m": "Ele", "": "Não informar"}
RELATIONS = {"familia": "Família", "amigo": "Amizade", "par": "Namoro ou casamento",
             "trabalho": "Trabalho"}
BUDGETS = {"ate50": "Até R$ 50", "ate150": "R$ 50 a R$ 150", "ate300": "R$ 150 a R$ 300",
           "ate500": "R$ 300 a R$ 500"}
# Faixa antiga ("mais de R$ 150") de perfis salvos na 0.1.2 e no Android 0.3.0-alpha1.
LEGACY_BUDGETS = {"mais150": "ate300"}

FEMALE = set("""
maria ana francisca antonia adriana juliana marcia fernanda patricia aline sandra camila
amanda bruna jessica leticia julia luciana vanessa mariana gabriela vera vitoria larissa
claudia beatriz rita luana sonia renata eliane isabela isabel raquel carmen carmem ester
esther rute ruth alice helena laura valentina sofia sophia manuela cecilia heloisa lorena
livia giovanna giovana yasmin lara clara luiza luisa lucia simone priscila daniela tatiane
tatiana debora michele michelle regina rosa rosangela angela fabiana kelly karen carla
cristiane edna irene lourdes natalia nathalia rafaela sabrina sara sarah thais viviane
ingrid ines raissa agatha eloa liz maya mirella nicole pietra rebeca joana joyce kamila
karla katia monica neide paula rayane      iris ivone lais
lis mabel noemi glaucia marlene eunice denise aparecida conceicao graca socorro gisele
adriele ariane elaine solange janaina jaqueline josiane cleide ivete berenice cibele
  jessica stephanie stefany tais beth betania marta martha carol
carolina luz dulce ilda hilda zilda nadia olga yara iara jade maite mel melissa milena
""".split())
MALE = set("""
jose joao antonio francisco carlos paulo pedro lucas luiz luis marcos gabriel rafael
daniel marcelo bruno eduardo felipe raimundo rodrigo manoel manuel mateus matheus andre
fernando fabio leonardo gustavo guilherme leandro tiago thiago anderson ricardo jorge
sebastiao vinicius roberto alexandre diego sergio claudio cesar samuel davi david miguel
arthur artur heitor bernardo theo enzo lorenzo benicio noah nicolas joaquim isaac levi
caio renan victor vitor igor hugo otavio julio mario cicero wagner wellington wesley
william jean jefferson kaique luan ruan emanuel ismael israel natan nathan benjamin
henrique ivan raul rui ruy adriano ailton airton edson nelson milton  
     gilberto valter walter luciano juliano flavio gilson
moises abel josue elias luca  milton marcio lauro joel noel rubens
""".split())
UNISEX = set("""
ariel darci darcy juraci alcione alex sasha kim dani cris jaci eli irani valdeci
joseli lucimar ivani deni denis noa lee
""".split())
FEMALE_ENDINGS = ("a", "ane", "ene", "iane", "ine", "ice", "ise", "ete", "elle", "iele",
                  "ielle", "ely")
MALE_ENDINGS = ("o", "son", "ton", "el", "or", "us", "os", "im", "an", "on", "ur", "iz")


def _normalize(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return plain.casefold().strip()


def guess_gender(name):
    """Retorna ("f" | "m" | "", origem). Origem: "lista", "terminação" ou "" se não souber."""
    words = _normalize(name).split()
    if not words:
        return "", ""
    first = words[0]
    if first in UNISEX:
        return "", ""
    if first in FEMALE:
        return "f", "lista"
    if first in MALE:
        return "m", "lista"
    if first.endswith(FEMALE_ENDINGS):
        return "f", "terminação"
    if first.endswith(MALE_ENDINGS):
        return "m", "terminação"
    return "", ""


@dataclass(frozen=True)
class Idea:
    title: str
    detail: str
    genders: str = "fm"      # "f", "m" ou "fm" (qualquer pessoa)
    budgets: tuple = ("ate50", "ate150", "ate300", "ate500")
    relations: tuple = ("familia", "amigo", "par", "trabalho")

    def fits(self, gender, budget, relation):
        # Sem tratamento informado, só entram ideias que servem para qualquer pessoa.
        return ((gender in self.genders if gender else self.genders == "fm")
                and budget in self.budgets and relation in self.relations)


B1, B2, B3, B4 = ("ate50",), ("ate150",), ("ate300",), ("ate500",)
NOT_WORK = ("familia", "amigo", "par")
CLOSE = ("familia", "par")
NEAR = CLOSE + ("amigo",)

GIFTS = [
    # Até R$ 50
    Idea("Livro escolhido a dedo", "Pense num assunto que a pessoa comentou nos últimos meses "
         "e escreva uma dedicatória na primeira página.", budgets=B1 + B2),
    Idea("Caneca personalizada", "Com uma piada interna ou uma foto de vocês. Encha com "
         "chocolates antes de entregar.", budgets=B1),
    Idea("Planta para casa", "Uma suculenta, uma jiboia ou um vaso de temperos, com um "
         "cartão explicando como cuidar.", budgets=B1),
    Idea("Kit de café especial", "Um pacote de café de torra fresca e um coador de pano "
         "ou uma prensa francesa.", budgets=B1 + B2),
    Idea("Vela aromática e incenso", "Aromas suaves, como lavanda ou baunilha, para um "
         "momento de descanso.", budgets=B1),
    Idea("Caderno ou agenda bonita", "Para quem gosta de anotar ideias, com uma caneta boa "
         "junto.", budgets=B1),
    Idea("Quebra-cabeça ou jogo de tabuleiro", "Algo para jogar em família ou com os "
         "amigos no fim de semana.", budgets=B1 + B2, relations=NOT_WORK),
    Idea("Chocolates artesanais", "Uma caixa de uma chocolateria local.", budgets=B1 + B2),
    Idea("Porta-retrato com uma foto especial", "Escolha uma foto de um momento marcante "
         "que vocês viveram.", budgets=B1, relations=NOT_WORK),
    Idea("Kit para a mesa de trabalho", "Uma planta pequena, um suporte para celular ou "
         "um mousepad bonito.", budgets=B1, relations=("trabalho",)),
    Idea("Pote de biscoitos ou doces caseiros", "Feitos por você, num pote de vidro com "
         "laço e etiqueta escrita à mão.", budgets=B1),
    Idea("Meias divertidas", "Com estampa de algo que a pessoa adora: café, gatos, "
         "futebol ou viagens.", budgets=B1, relations=NOT_WORK),
    Idea("Chá especial com xícara", "Uma seleção de chás e uma xícara bonita para as "
         "tardes de descanso.", budgets=B1 + B2),
    Idea("Kit de esmaltes e lixa", "Cores da estação num estojo pequeno.", genders="f",
         budgets=B1, relations=NEAR),
    Idea("Boné ou chaveiro do time", "Para quem acompanha os jogos toda semana.",
         genders="m", budgets=B1, relations=NEAR),
    # R$ 50 a R$ 150
    Idea("Cesta de café da manhã", "Pães, frutas, geleia e um suco. Dá para montar em casa "
         "ou encomendar numa padaria do bairro.", budgets=B2),
    Idea("Kit de cuidados com a pele", "Hidratante, protetor solar e um sabonete facial de "
         "boa marca.", budgets=B2 + B3),
    Idea("Carteira de couro", "Simples e durável, com espaço para cartões.", budgets=B2 + B3),
    Idea("Camiseta de time, banda ou série favorita", "Confirme o tamanho com alguém "
         "próximo antes de comprar.", budgets=B1 + B2, relations=NOT_WORK),
    Idea("Assinatura de streaming ou música", "Três ou seis meses do serviço que a pessoa "
         "mais usa.", budgets=B2),
    Idea("Garrafa térmica de qualidade", "Mantém café quente ou água gelada o dia todo.",
         budgets=B1 + B2),
    Idea("Álbum de fotos impresso", "Reúna fotos do último ano em ordem, com legendas "
         "escritas à mão.", budgets=B2, relations=NEAR),
    Idea("Lembrança coletiva da equipe", "Um cartão assinado por todos e um mimo comprado "
         "com uma vaquinha.", budgets=B1 + B2 + B3, relations=("trabalho",)),
    Idea("Kit para barba", "Óleo, balm e um pente de madeira.", genders="m", budgets=B1 + B2,
         relations=NEAR),
    Idea("Vinho ou espumante para brindar", "Escolha um rótulo bem avaliado e entregue com "
         "duas taças, se for alguém próximo.", budgets=B2 + B3),
    Idea("Luminária de leitura ou de mesa", "Luz quente e regulável, para ler ou trabalhar "
         "à noite.", budgets=B2 + B3),
    Idea("Curso online", "Fotografia, idiomas, culinária ou finanças: algo que a pessoa "
         "já disse que queria aprender.", budgets=B2 + B3 + B4),
    Idea("Bijuteria ou acessório delicado", "Brincos, colar ou pulseira num estilo "
         "parecido com o que ela já usa.", genders="f", budgets=B2 + B3, relations=NEAR),
    # R$ 150 a R$ 300
    Idea("Fone de ouvido sem fio", "Útil no dia a dia, para música, ligações e "
         "caminhadas.", budgets=B2 + B3),
    Idea("Perfume", "Se não souber a preferência, prefira uma fragrância leve ou um vale "
         "para escolher na loja.", budgets=B2 + B3 + B4, relations=NEAR),
    Idea("Bolsa ou necessaire", "Num tom neutro, fácil de combinar.", genders="f",
         budgets=B2 + B3 + B4, relations=NEAR),
    Idea("Experiência: aula ou oficina", "Cerâmica, culinária, dança ou fotografia. Vale "
         "mais se for para fazer junto.", budgets=B2 + B3, relations=NOT_WORK),
    Idea("Jantar num restaurante especial", "Reserve com antecedência e avise que é "
         "aniversário; muitos lugares preparam uma surpresa.", budgets=B3 + B4,
         relations=NEAR),
    Idea("Ingressos para show, teatro ou jogo", "Melhor ainda se forem dois: um para você "
         "ir junto.", budgets=B2 + B3 + B4, relations=NOT_WORK),
    Idea("Kit de churrasco ou de cozinha", "Avental, tábua e uma faca boa para quem gosta "
         "de cozinhar.", budgets=B2 + B3, relations=NOT_WORK),
    Idea("Mochila ou bolsa de viagem", "Para quem está sempre de malas prontas.",
         budgets=B3 + B4, relations=NEAR),
    Idea("Cesta gourmet", "Queijos, vinho, azeite, geleias e castanhas numa cesta bonita. "
         "Agrada em quase qualquer relação.", budgets=B3 + B4),
    Idea("Caixa de som bluetooth", "Pequena e resistente à água, para levar à praia ou "
         "usar em casa.", budgets=B3 + B4),
    Idea("Kit de escritório caprichado", "Caderno de capa de couro, caneta de boa marca e "
         "um porta-cartões.", budgets=B3, relations=("trabalho", "amigo", "familia")),
    Idea("Tênis ou roupa de academia", "Para quem treina ou começou a caminhar. Confirme "
         "o número antes.", budgets=B3 + B4, relations=NEAR),
    Idea("Passeio ou dia de spa", "Um dia de descanso, massagem ou ofurô.", budgets=B3 + B4,
         relations=CLOSE),
    Idea("Kit de ferramentas ou de bike", "Para quem gosta de consertar as coisas ou "
         "pedalar no fim de semana.", genders="m", budgets=B3, relations=NEAR),
    Idea("Mala de mão", "Leve e com rodinhas boas, para a próxima viagem.", budgets=B3 + B4,
         relations=NEAR),
    # R$ 300 a R$ 500
    Idea("Relógio ou smartwatch", "Para quem gosta de acompanhar a rotina ou os "
         "exercícios.", budgets=B4, relations=CLOSE),
    Idea("Kindle ou leitor de livros digitais", "Para quem lê muito e viaja com "
         "frequência. Procure promoções, que são frequentes.", budgets=B4, relations=NEAR),
    Idea("Cafeteira de cápsulas ou elétrica", "Com uma caixa de cápsulas ou um café "
         "especial para estrear.", budgets=B3 + B4),
    Idea("Fone com cancelamento de ruído", "Para quem trabalha em lugar barulhento ou "
         "viaja muito.", budgets=B4),
    Idea("Air fryer ou eletroportátil desejado", "Pergunte com jeito o que está faltando na "
         "cozinha antes de comprar.", budgets=B4, relations=CLOSE),
    Idea("Noite em pousada ou hotel perto", "Um fim de semana curto, sem precisar pegar "
         "estrada longa.", budgets=B4, relations=CLOSE),
    Idea("Semijoia ou joia simples", "Um ponto de luz, uma corrente fina ou um anel "
         "delicado.", genders="f", budgets=B4, relations=CLOSE),
    Idea("Jaqueta ou peça de roupa de qualidade", "Uma peça que dure anos, no estilo que "
         "a pessoa já usa.", budgets=B4, relations=CLOSE),
    Idea("Ensaio fotográfico", "Sozinho, em casal ou em família, com um fotógrafo da "
         "cidade.", budgets=B4, relations=CLOSE),
    Idea("Presente coletivo da equipe", "Somando a vaquinha, dá para dar algo que a pessoa "
         "quer muito, como um fone bom ou uma cafeteira.", budgets=B4,
         relations=("trabalho",)),
    Idea("Mochila para notebook", "Com compartimento acolchoado e boa para o dia a dia.",
         budgets=B3 + B4),
    # Qualquer valor
    Idea("Vale-presente", "Numa livraria, loja de roupas ou aplicativo de comida. Prático "
         "quando você não conhece bem os gostos.", budgets=B1 + B2 + B3 + B4),
    Idea("Doações em nome da pessoa", "Para uma causa que ela apoia, com um cartão "
         "contando o gesto.", budgets=B1 + B2 + B3 + B4),
]

MOMENTS = [
    Idea("Ligue logo cedo", "Seja uma das primeiras pessoas a dar parabéns, por ligação, "
         "não só por mensagem."),
    Idea("Carta escrita à mão", "Conte uma lembrança boa que vocês têm juntos e o que ela "
         "significa para você."),
    Idea("Café da manhã surpresa", "Prepare a mesa antes de a pessoa acordar ou leve até "
         "ela.", relations=CLOSE),
    Idea("Vídeo com recados", "Junte mensagens curtas de amigos e família num único "
         "vídeo.", relations=NOT_WORK),
    Idea("Playlist com a cara dela", "Músicas que marcaram momentos que vocês viveram.",
         genders="f", relations=NOT_WORK),
    Idea("Playlist com a cara dele", "Músicas que marcaram momentos que vocês viveram.",
         genders="m", relations=NOT_WORK),
    Idea("Bolo caseiro", "Mesmo simples, um bolo feito por você vale mais que o mais caro "
         "da confeitaria."),
    Idea("Mesa decorada no trabalho", "Balões, um cartaz de parabéns e um lanche no "
         "intervalo.", relations=("trabalho",)),
    Idea("Parabéns cantado na reunião", "Combine com a equipe para cantar no início da "
         "primeira reunião do dia.", relations=("trabalho",)),
    Idea("Refaça um programa marcante", "Volte ao lugar do primeiro encontro ou de uma "
         "viagem que marcou vocês.", relations=CLOSE + ("amigo",)),
    Idea("Dia sem tarefas", "Assuma as tarefas da casa ou do dia para a pessoa só "
         "descansar.", relations=CLOSE),
    Idea("Encontro com os amigos", "Organize um almoço ou um encontro rápido com quem "
         "ela mais gosta.", relations=NOT_WORK),
    Idea("Cartão assinado pela família", "Passe um cartão grande para cada um escrever "
         "uma frase antes da festa.", relations=("familia",)),
    Idea("Almoço com a equipe", "Combine um almoço fora no dia, com a conta da pessoa "
         "dividida entre os colegas.", relations=("trabalho",)),
    Idea("Surpresa no meio do dia", "Mande entregar flores, um doce ou um lanche onde a "
         "pessoa estiver."),
    Idea("Mensagem pública de carinho", "Uma foto antiga com uma legenda especial nas "
         "redes, se a pessoa gostar de exposição."),
]

MESSAGES = {
    "f": ["Feliz aniversário, {nome}! Que este novo ano venha cheio de saúde, alegria e "
          "momentos bons ao lado de quem você ama.",
          "Parabéns, {nome}! Obrigado por fazer parte da minha vida. Você é muito querida.",
          "{nome}, hoje o dia é todo seu. Que não falte motivo para sorrir. Feliz "
          "aniversário!"],
    "m": ["Feliz aniversário, {nome}! Que este novo ano venha cheio de saúde, alegria e "
          "momentos bons ao lado de quem você ama.",
          "Parabéns, {nome}! Obrigado por fazer parte da minha vida. Você é muito querido.",
          "{nome}, hoje o dia é todo seu. Que não falte motivo para sorrir. Feliz "
          "aniversário!"],
    "": ["Feliz aniversário, {nome}! Que este novo ano venha cheio de saúde, alegria e "
         "momentos bons ao lado de quem você ama.",
         "Parabéns, {nome}! Obrigado por fazer parte da minha vida.",
         "{nome}, hoje o dia é todo seu. Que não falte motivo para sorrir. Feliz "
         "aniversário!"],
}


def _key(person_id):
    return f"gift_profile:{person_id}"


def load_profile(store, person):
    """Perfil salvo; sem perfil, usa o gênero sugerido pelo nome."""
    saved = store.get(_key(person.id)) or {}
    gender, source = guess_gender(person.name)
    return {"gender": saved.get("gender", gender),
            "relation": saved.get("relation", "amigo"),
            "budget": LEGACY_BUDGETS.get(saved.get("budget"), saved.get("budget", "ate150")),
            "suggested": "gender" not in saved and bool(source)}


def save_profile(store, person, gender, relation, budget):
    if gender not in GENDERS or relation not in RELATIONS or budget not in BUDGETS:
        raise ValueError("Perfil de presente inválido.")
    store.set(_key(person.id), {"gender": gender, "relation": relation, "budget": budget})


def suggest(person, gender="", relation="amigo", budget="ate150", rng=None, count=4):
    """Sorteia presentes, uma ideia para o dia e uma mensagem, sem repetir na mesma rodada."""
    rng = rng or random.Random()
    budget = LEGACY_BUDGETS.get(budget, budget)
    gifts = [i for i in GIFTS if i.fits(gender, budget, relation)]
    moments = [i for i in MOMENTS if i.fits(gender, "ate50", relation)]
    first = person.name.split()[0]
    return {
        "gifts": rng.sample(gifts, min(count, len(gifts))),
        "moment": rng.choice(moments),
        "message": rng.choice(MESSAGES[gender]).format(nome=first),
    }
