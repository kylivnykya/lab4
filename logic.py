import logging

PORTAL_NAME = "PIXELVERSE"


class PortalError(Exception):
    pass


class Player:
    def __init__(self, username, age, genre):
        self.username = username
        self.age = age
        self.level = 1
        self.points = 0
        self.favorite_genre = genre
        self.status = "Активний"
        self.__balance = 100.0

    def add_points(self, amount):
        if amount > 0:
            self.points = self.points + amount
            self.level = self.points // 100 + 1
            logging.info("Нараховано балів: %s", amount)

    def get_balance(self):
        return self.__balance

    def add_money(self, amount):
        if amount > 0:
            self.__balance = self.__balance + amount
            logging.info("Баланс поповнено на %s грн", amount)
            return True
        else:
            logging.warning("Невдала спроба поповнення: сума %s", amount)
            return False

    def pay(self, price):
        if price <= self.__balance:
            self.__balance = self.__balance - price
            logging.info("Оплата %s грн пройшла", price)
            return True
        else:
            logging.warning("Оплата %s грн не пройшла: не вистачає коштів", price)
            return False

    def to_dict(self):
        return {
            "username": self.username,
            "age": self.age,
            "level": self.level,
            "points": self.points,
            "balance": self.__balance,
            "genre": self.favorite_genre,
            "status": self.status,
        }


class PremiumPlayer(Player):
    def __init__(self, username, age, genre):
        super().__init__(username, age, genre)
        self.status = "Преміум"
        self.bonus = 2

    def add_points(self, amount):
        super().add_points(amount * self.bonus)

    def to_dict(self):
        data = super().to_dict()
        data["bonus"] = self.bonus
        return data


class Game:
    def __init__(self, title, genre, age_limit, rating, price=0.0):
        self.title = title
        self.genre = genre
        self.age_limit = age_limit
        self.rating = rating
        self.players_online = 0
        self.is_available = True
        self.price = price

    def update_rating(self, new_rating):
        if new_rating >= 0 and new_rating <= 10:
            average = (self.rating + new_rating) / 2
            self.rating = round(average, 1)

    def toggle_availability(self):
        self.is_available = not self.is_available

    def to_dict(self):
        return {
            "title": self.title,
            "genre": self.genre,
            "age_limit": self.age_limit,
            "rating": self.rating,
            "price": self.price,
            "is_available": self.is_available,
        }


class GameSession:
    def __init__(self, session_id, player, game):
        self.session_id = session_id
        self.player = player
        self.game = game
        self.duration = 0
        self.score = 0
        self.status = "Активний"

    def finish(self, duration, score):
        self.duration = duration
        self.score = score
        self.status = "Завершений"
        self.player.add_points(score)
        logging.info("Сеанс %s у грі %s завершено", self.session_id, self.game.title)

    def cancel(self):
        self.status = "Скасований"

    def to_dict(self):
        return {
            "id": self.session_id,
            "game": self.game.title,
            "duration": self.duration,
            "score": self.score,
            "status": self.status,
        }


class GameLibrary:
    def __init__(self, filename=None):
        self.games = []
        self.total_games = 0
        self.categories = []
        self.owner = PORTAL_NAME
        self.is_open = True
        self.version = "1.0"
        self.featured_game = "Minecraft"
        if filename is not None:
            self.load_from_file(filename)

    def load_from_file(self, filename):
        try:
            with open(filename, "r", encoding="utf-8") as file:
                for line in file:
                    parts = line.strip().split(";")
                    if len(parts) != 5:
                        continue
                    title = parts[0]
                    genre = parts[1]
                    age_limit = int(parts[2])
                    rating = float(parts[3])
                    price = float(parts[4])
                    self.add_game(Game(title, genre, age_limit, rating, price))
            logging.info("З файлу %s завантажено ігор: %s", filename, self.total_games)
        except FileNotFoundError:
            logging.error("Файл %s не знайдено", filename)
        except ValueError:
            logging.error("Помилка в даних файлу %s", filename)

    def add_game(self, game):
        self.games.append(game)
        self.total_games = len(self.games)
        if game.genre not in self.categories:
            self.categories.append(game.genre)

    def find_game(self, title):
        for game in self.games:
            if game.title.lower() == title.strip().lower():
                return game
        return None


class Review:
    def __init__(self, author, game_title, rating, comment):
        self.author = author
        self.game_title = game_title
        self.rating = rating
        self.comment = comment
        self.likes = 0
        self.is_published = True

    def add_like(self):
        self.likes = self.likes + 1

    def toggle_publish(self):
        self.is_published = not self.is_published

    def to_dict(self):
        return {
            "game": self.game_title,
            "author": self.author,
            "rating": self.rating,
            "comment": self.comment,
        }


def load_player(filename):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            lines = file.read().splitlines()
        username = lines[0]
        age = int(lines[1])
        genre = lines[2]
        premium = lines[3]
    except FileNotFoundError:
        logging.error("Файл %s не знайдено", filename)
        return None
    except (ValueError, IndexError):
        logging.error("Неправильні дані у файлі %s", filename)
        return None

    if premium.lower() == "так":
        player = PremiumPlayer(username, age, genre)
    else:
        player = Player(username, age, genre)
    logging.info("Гравця завантажено, статус: %s", player.status)
    return player


class Portal:
    def __init__(self, player, library):
        self.player = player
        self.library = library
        self.sessions = []
        self.reviews = []

    def get_profile(self):
        return self.player.to_dict()

    def get_games(self):
        result = []
        for game in self.library.games:
            result.append(game.to_dict())
        return result

    def add_money(self, amount):
        if not self.player.add_money(amount):
            raise PortalError("Сума має бути більшою за 0")
        return {"balance": self.player.get_balance()}

    def play(self, title, duration, score):
        if duration <= 0 or score < 0:
            raise PortalError("Час має бути більшим за 0, а бали не можуть бути від'ємними")

        game = self.library.find_game(title)
        if game is None:
            raise PortalError("Гри «" + title + "» немає в каталозі")
        if not game.is_available:
            raise PortalError("Гра зараз недоступна")
        if self.player.age < game.age_limit:
            raise PortalError("Ця гра доступна з " + str(game.age_limit) + " років")
        if not self.player.pay(game.price):
            raise PortalError("Недостатньо коштів, щоб купити " + game.title)

        session = GameSession(len(self.sessions) + 1, self.player, game)
        self.sessions.append(session)
        session.finish(duration, score)

        result = session.to_dict()
        result["points"] = self.player.points
        result["level"] = self.player.level
        result["balance"] = self.player.get_balance()
        return result

    def add_review(self, title, rating, comment):
        if rating < 0 or rating > 10:
            raise PortalError("Оцінка має бути від 0 до 10")
        if comment.strip() == "":
            raise PortalError("Напишіть текст відгуку")

        game = self.library.find_game(title)
        if game is None:
            raise PortalError("Гри «" + title + "» немає в каталозі")

        review = Review(self.player.username, game.title, rating, comment.strip())
        self.reviews.append(review)
        game.update_rating(rating)
        logging.info("Додано відгук до гри %s", game.title)
        return {"game": game.title, "new_rating": game.rating}

    def get_history(self):
        sessions = []
        for session in self.sessions:
            sessions.append(session.to_dict())
        reviews = []
        for review in self.reviews:
            reviews.append(review.to_dict())
        return {"sessions": sessions, "reviews": reviews}
