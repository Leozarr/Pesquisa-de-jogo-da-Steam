from flask import Flask, render_template, request, jsonify
import requests
import random
from bs4 import BeautifulSoup

app = Flask(__name__)

HEADERS = {"User-Agent": "Mozilla/5.0"}

JOGOS_POPULARES = [730, 570, 578080, 271590, 1245620, 1091500, 1938090, 359550, 4000, 292030]
# CS2, Dota 2, PUBG, GTA V, Elden Ring, Cyberpunk 2077, Call of Duty, Rainbow Six, Garry's Mod, The Witcher 3

def buscar_appid(nome_jogo):
    url = "https://store.steampowered.com/api/storesearch/"
    params = {"term": nome_jogo, "cc": "br", "l": "portuguese"}
    resposta = requests.get(url, params=params, headers=HEADERS)
    dados = resposta.json()
    if dados.get("total", 0) > 0:
        item = dados["items"][0]
        return item["id"], item["name"]
    return None, None

def buscar_jogadores_ativos(appid):
    url = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
    resposta = requests.get(url, params={"appid": appid}, headers=HEADERS)
    dados = resposta.json()
    return dados.get("response", {}).get("player_count")

def buscar_detalhes_jogo(appid):
    url = "https://store.steampowered.com/api/appdetails"
    resposta = requests.get(url, params={"appids": appid, "cc": "br", "l": "portuguese"}, headers=HEADERS)
    dados = resposta.json()
    info = dados.get(str(appid), {})
    if info.get("success"):
        return info["data"].get("name"), info["data"].get("header_image")
    return None, None

def buscar_historico_mensal(appid, quantidade_meses=6):
    url = f"https://steamcharts.com/app/{appid}"
    resposta = requests.get(url, headers=HEADERS)
    if resposta.status_code != 200:
        return []

    soup = BeautifulSoup(resposta.text, "html.parser")
    tabela = soup.find("table", class_="common-table")
    if not tabela or not tabela.find("tbody"):
        return []

    linhas = tabela.find("tbody").find_all("tr")[:quantidade_meses]
    historico = []

    for linha in linhas:
        colunas = linha.find_all("td")
        if len(colunas) < 2:
            continue
        mes = colunas[0].get_text(strip=True)
        media_texto = colunas[1].get_text(strip=True).replace(",", "")
        try:
            media = int(float(media_texto))
            historico.append({"mes": mes, "media": media})
        except ValueError:
            continue

    historico.reverse()
    return historico

@app.route("/", methods=["GET", "POST"])
def index():
    resultado = None
    erro = None

    if request.method == "POST":
        nome_jogo = request.form.get("nome_jogo", "").strip()

        if nome_jogo:
            appid, nome_oficial = buscar_appid(nome_jogo)

            if appid:
                jogadores_agora = buscar_jogadores_ativos(appid)
                historico = buscar_historico_mensal(appid)
                imagem = f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg"

                if jogadores_agora is not None:
                    resultado = {
                        "nome": nome_oficial,
                        "jogadores_agora": jogadores_agora,
                        "historico": historico,
                        "imagem": imagem
                    }
                else:
                    erro = "Não foi possível obter os dados desse jogo."
            else:
                erro = "Jogo não encontrado."

    return render_template("index.html", resultado=resultado, erro=erro)
@app.route("/api/jogo-aleatorio")
def jogo_aleatorio():
    appid = random.choice(JOGOS_POPULARES)
    nome, imagem = buscar_detalhes_jogo(appid)
    jogadores = buscar_jogadores_ativos(appid)

    if nome and jogadores is not None:
        return jsonify({"nome": nome, "imagem": imagem, "jogadores": jogadores})
    return jsonify({"erro": True})

if __name__ == "__main__":
    app.run(debug=True)