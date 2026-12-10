"""Minimal Android Pygame smoke-test application."""

import pygame


def main():
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Beachcomber Android POC")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 52)
    title = font.render("Android Pygame POC", True, (250, 244, 224))
    title_rect = title.get_rect(center=screen.get_rect().center)
    running = True

    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False

            screen.fill((35, 105, 126))
            screen.blit(title, title_rect)
            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
