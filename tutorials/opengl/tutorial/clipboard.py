import pygame


class Clipboard:
    def copy(self, text):
        try:
            pygame.scrap.put_text(text)
        except pygame.error as error:
            print(f"Copying failed: {error}")

    def text(self):
        try:
            return pygame.scrap.get_text() if pygame.scrap.has_text() else ""
        except pygame.error as error:
            print(f"Pasting failed: {error}")
            return ""
