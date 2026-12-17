import logging
import os

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from logic import Portal, PortalError, GameLibrary, load_player

os.chdir(os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(
    filename="lab4.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
)


def create_portal():
    player = load_player("player.txt")
    if player is None:
        raise SystemExit("Не вдалося прочитати файл player.txt")
    library = GameLibrary("games.txt")
    return Portal(player, library)


app = FastAPI()
portal = create_portal()


class MoneyRequest(BaseModel):
    amount: float


class PlayRequest(BaseModel):
    title: str
    duration: int
    score: int


class ReviewRequest(BaseModel):
    title: str
    rating: float
    comment: str


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/style.css")
def style():
    return FileResponse("style.css")


@app.get("/api/profile")
def get_profile():
    return portal.get_profile()


@app.get("/api/games")
def get_games():
    return portal.get_games()


@app.get("/api/history")
def get_history():
    return portal.get_history()


@app.post("/api/money")
def add_money(data: MoneyRequest):
    try:
        return portal.add_money(data.amount)
    except PortalError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/play")
def play(data: PlayRequest):
    try:
        return portal.play(data.title, data.duration, data.score)
    except PortalError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/review")
def add_review(data: ReviewRequest):
    try:
        return portal.add_review(data.title, data.rating, data.comment)
    except PortalError as error:
        raise HTTPException(status_code=400, detail=str(error))


if __name__ == "__main__":
    print("Сервер запущено!")
    print("Відкрийте в браузері: http://127.0.0.1:8000")
    print("Щоб зупинити сервер, натисніть Ctrl + C")
    logging.info("Сервер запущено")
    uvicorn.run(app, host="127.0.0.1", port=8000)
