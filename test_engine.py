import unittest

from engine import Card, COLORS, UnoGame, build_deck


class UnoEngineTests(unittest.TestCase):
    def test_deck_has_108_cards(self):
        deck = build_deck()
        self.assertEqual(len(deck), 108)

    def test_game_requires_two_players(self):
        game = UnoGame(1, 10)
        with self.assertRaises(ValueError):
            game.start()

    def test_play_and_turn(self):
        game = UnoGame(1, 10)
        game.add_player(20, "Player")
        game.deck = build_deck()
        for player in game.players:
            player.hand = [Card("red", "5"), Card("blue", "1")]
        game.discard = [Card("red", "3")]
        game.started = True

        played = game.play_card(10, 0)
        self.assertEqual(played.label(), "Red 5")
        self.assertEqual(game.current_player.user_id, 20)

    def test_wild_draw_four_forces_next_player_to_draw(self):
        game = UnoGame(1, 10)
        game.add_player(20, "Player")
        game.deck = build_deck()
        game.players[0].hand = [Card(None, "draw4"), Card("blue", "7")]
        game.players[1].hand = [Card("green", "1")]
        game.discard = [Card("red", "3")]
        game.started = True

        game.play_card(10, 0, "blue")
        self.assertEqual(len(game.players[1].hand), 5)
        self.assertEqual(game.current_player.user_id, 10)

    def test_winner(self):
        game = UnoGame(1, 10)
        game.add_player(20, "Player")
        game.deck = build_deck()
        game.players[0].hand = [Card("red", "5")]
        game.players[1].hand = [Card("blue", "1")]
        game.discard = [Card("red", "3")]
        game.started = True

        game.play_card(10, 0)
        self.assertTrue(game.finished)
        self.assertEqual(game.winner.user_id, 10)


if __name__ == "__main__":
    unittest.main()
