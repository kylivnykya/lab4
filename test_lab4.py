import unittest

from fastapi.testclient import TestClient

import main
from logic import Player, PremiumPlayer, Game, GameLibrary, Portal, PortalError


def make_portal(player):
    library = GameLibrary()
    library.add_game(Game("Minecraft", "Пісочниця", 7, 9.5, 299))
    library.add_game(Game("Roblox", "Пригоди", 7, 8.5, 0))
    library.add_game(Game("The Sims 4", "Симулятор", 12, 9.0, 0))
    return Portal(player, library)


class TestPortal(unittest.TestCase):

    def test_play_free_game(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        result = portal.play("Roblox", 30, 150)
        self.assertEqual(result["level"], 2)
        self.assertEqual(result["balance"], 100.0)
        self.assertEqual(len(portal.sessions), 1)

    def test_premium_gets_double_points(self):
        portal = make_portal(PremiumPlayer("Оля", 12, "Пригоди"))
        result = portal.play("Roblox", 30, 150)
        self.assertEqual(result["points"], 300)

    def test_play_not_enough_money(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.play("Minecraft", 30, 150)
        self.assertEqual(portal.player.get_balance(), 100.0)
        self.assertEqual(len(portal.sessions), 0)

    def test_play_unknown_game(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.play("Tetris", 30, 150)

    def test_play_too_young(self):
        portal = make_portal(Player("Оля", 11, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.play("The Sims 4", 30, 150)

    def test_play_age_boundary(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        result = portal.play("The Sims 4", 30, 150)
        self.assertEqual(result["status"], "Завершений")

    def test_play_zero_minutes(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.play("Roblox", 0, 150)

    def test_add_money(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        result = portal.add_money(200)
        self.assertEqual(result["balance"], 300.0)

    def test_add_wrong_money(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.add_money(-5)

    def test_add_review(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        result = portal.add_review("Roblox", 10, "Клас!")
        self.assertEqual(result["new_rating"], 9.2)
        self.assertEqual(len(portal.reviews), 1)

    def test_review_wrong_rating(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.add_review("Roblox", 11, "Клас!")

    def test_review_empty_comment(self):
        portal = make_portal(Player("Оля", 12, "Пригоди"))
        with self.assertRaises(PortalError):
            portal.add_review("Roblox", 8, "   ")


class TestServer(unittest.TestCase):

    def setUp(self):
        main.portal = make_portal(Player("Оля", 12, "Пригоди"))
        self.client = TestClient(main.app)

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("PIXELVERSE", response.text)

    def test_style_file(self):
        response = self.client.get("/style.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn("button", response.text)

    def test_get_profile(self):
        response = self.client.get("/api/profile")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "Оля")

    def test_get_games(self):
        response = self.client.get("/api/games")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 3)

    def test_add_money(self):
        response = self.client.post("/api/money", json={"amount": 50})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["balance"], 150.0)

    def test_add_wrong_money(self):
        response = self.client.post("/api/money", json={"amount": -50})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Сума має бути більшою за 0")

    def test_play(self):
        response = self.client.post("/api/play", json={"title": "Roblox", "duration": 30, "score": 150})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["game"], "Roblox")

    def test_play_not_enough_money(self):
        response = self.client.post("/api/play", json={"title": "Minecraft", "duration": 30, "score": 150})
        self.assertEqual(response.status_code, 400)

    def test_play_wrong_data(self):
        response = self.client.post("/api/play", json={"title": "Roblox", "duration": "багато", "score": 150})
        self.assertEqual(response.status_code, 422)

    def test_history_after_play(self):
        self.client.post("/api/play", json={"title": "Roblox", "duration": 30, "score": 150})
        response = self.client.get("/api/history")
        self.assertEqual(len(response.json()["sessions"]), 1)


if __name__ == "__main__":
    unittest.main()
