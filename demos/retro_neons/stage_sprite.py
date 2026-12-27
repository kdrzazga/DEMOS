import pygame


class StageSprite:

    def __init__(self, image):
        self.image = image
        self.width, self.height = image.get_size()
        self.left = 0.0
        self.bottom = 0.0
        self.scale_across = 1.0
        self.scale_up = 1.0
        self.opacity = 1.0
        self.scaled_image = image

    @classmethod
    def from_file(cls, path):
        return cls(pygame.image.load(path).convert_alpha())

    def set_scale(self, scale):
        self.scale_across = scale
        self.scale_up = scale

    def place(self, left, bottom):
        self.left = left
        self.bottom = bottom

    def draw(self, surface):
        area = self._area_on(surface)
        if not area.colliderect(surface.get_rect()):
            return
        if self.scaled_image.get_size() != area.size:
            self.scaled_image = pygame.transform.smoothscale(self.image, area.size)
        self.scaled_image.set_alpha(round(255 * self.opacity))
        surface.blit(self.scaled_image, area)

    def _area_on(self, surface):
        area = pygame.Rect(0, 0, max(1, round(self.width * self.scale_across)), max(1, round(self.height * self.scale_up)))
        area.center = (round(self.left + self.width / 2), round(surface.get_height() - self.bottom - self.height / 2))
        return area
