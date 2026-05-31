# ============================================================================
# array of OBSTACLEs
# ============================================================================
import pygame
import random
import math

pygame.init()

# ============================================================================
# GLOBAL CONSTANTS
# ============================================================================
WIDTH, HEIGHT = 700, 700
GOAL = pygame.math.Vector2(350, 10)
BLOCK_THICKNESS = 40

LIGHT_BLUE = (181,231,235)

# Set up the display (required before convert_alpha())
screen = pygame.display.set_mode((WIDTH, HEIGHT)) 

block_image = pygame.image.load('assets/block.png').convert_alpha()
scaled_image = pygame.transform.scale(block_image, (BLOCK_THICKNESS, BLOCK_THICKNESS))

ground_image = pygame.image.load('assets/ground.png').convert_alpha()
ground = pygame.transform.scale(ground_image, (WIDTH, 90))

# List of pygame.Rect obstacles
OBSTACLES = [
    pygame.Rect(200, 150, 25 * BLOCK_THICKNESS, BLOCK_THICKNESS),
    pygame.Rect(0, 400, 10 * BLOCK_THICKNESS, BLOCK_THICKNESS),
    # pygame.Rect(100, 550, 40 * BLOCK_THICKNESS, BLOCK_THICKNESS),
    pygame.Rect(600, 550, BLOCK_THICKNESS, 4 * BLOCK_THICKNESS),
]

# Pre-scale images for each obstacle (do this once)
# OBSTACLE_IMAGES = []
# for obs in OBSTACLES:
#     scaled_image = pygame.transform.scale(block_image, (BLOCK_THICKNESS, BLOCK_THICKNESS))
#     OBSTACLE_IMAGES.append(scaled_image)

POPULATION_SIZE = 1000
BRAIN_SIZE = 1000
MUTATION_RATE = 0.01
MAX_VELOCITY = 5
FPS = 100

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)


pygame.display.set_caption("Genetic Algorithm - Smart Dots")
clock = pygame.time.Clock()

# ============================================================================
# BRAIN CLASS
# ============================================================================
class Brain:
    def __init__(self, size):
        self.directions = []
        self.step = 0
        self.size = size
        self.randomize()
    
    def randomize(self):
        self.directions = []
        for _ in range(self.size):
            angle = random.random() * 2 * math.pi
            self.directions.append(pygame.math.Vector2(math.cos(angle), math.sin(angle)))
    
    def clone(self):
        clone = Brain(self.size)
        clone.directions = [d.copy() for d in self.directions]
        return clone
    
    def mutate(self):
        for i in range(len(self.directions)):
            if random.random() < MUTATION_RATE:
                angle = random.random() * 2 * math.pi
                self.directions[i] = pygame.math.Vector2(math.cos(angle), math.sin(angle))


# ============================================================================
# DOT CLASS
# ============================================================================
class Dot:
    def __init__(self):
        self.brain = Brain(BRAIN_SIZE)
        self.pos = pygame.math.Vector2(WIDTH / 2, HEIGHT - 10)
        self.vel = pygame.math.Vector2(0, 0)
        self.acc = pygame.math.Vector2(0, 0)
        
        self.dead = False
        self.reached_goal = False
        self.is_best = False
        self.fitness = 0
    
    def show(self, surface):
        radius = 4 if self.is_best else 2
        color = GREEN if self.is_best else BLACK
        pygame.draw.circle(surface, color, (int(self.pos.x), int(self.pos.y)), radius)
    
    def move(self):
        if self.brain.step < len(self.brain.directions):
            self.acc = self.brain.directions[self.brain.step]
            self.brain.step += 1
        else:
            self.dead = True
        
        self.vel += self.acc
        
        vel_len = self.vel.length()
        if vel_len > MAX_VELOCITY:
            self.vel.scale_to_length(MAX_VELOCITY)
            
        self.pos += self.vel
    
    def update(self):
        if not self.dead and not self.reached_goal:
            self.move()
            
            # Boundary check
            if self.pos.x < 2 or self.pos.y < 2 or self.pos.x > WIDTH - 2 or self.pos.y > HEIGHT - 2:
                self.dead = True
            # Goal check
            elif self.pos.distance_to(GOAL) < 5:
                self.reached_goal = True
            # ✅ CHANGED: Check against all obstacles in the array
            else:
                for obs in OBSTACLES:
                    if obs.collidepoint((self.pos.x, self.pos.y)):
                        self.dead = True
                        break
    
    def calculate_fitness(self):
        if self.reached_goal:
            self.fitness = 1.0/16.0 + 10000.0 / (self.brain.step * self.brain.step)
        else:
            dist = self.pos.distance_to(GOAL)
            self.fitness = 1.0 / (dist * dist)
    
    def gimme_baby(self):
        baby = Dot()
        baby.brain = self.brain.clone()
        return baby


# ============================================================================
# POPULATION CLASS
# ============================================================================
class Population:
    def __init__(self, size):
        self.dots = [Dot() for _ in range(size)]
        self.fitness_sum = 0
        self.gen = 1
        self.best_dot_index = 0
        self.min_step = 1000
    
    def show(self, surface):
        for dot in self.dots[1:]:
            dot.show(surface)
        self.dots[0].show(surface)
    
    def update(self):
        for dot in self.dots:
            if dot.brain.step > self.min_step:
                dot.dead = True
            else:
                dot.update()
    
    def calculate_fitness(self):
        for dot in self.dots:
            dot.calculate_fitness()
    
    def all_dots_dead(self):
        return all(dot.dead or dot.reached_goal for dot in self.dots)
    
    def calculate_fitness_sum(self):
        self.fitness_sum = sum(dot.fitness for dot in self.dots)
    
    def select_parent(self):
        rand = random.random() * self.fitness_sum
        running_sum = 0
        for dot in self.dots:
            running_sum += dot.fitness
            if running_sum > rand:
                return dot
        return self.dots[-1]
    
    def set_best_dot(self):
        max_fitness = -1
        max_index = 0
        for i, dot in enumerate(self.dots):
            if dot.fitness > max_fitness:
                max_fitness = dot.fitness
                max_index = i
        
        self.best_dot_index = max_index
        
        if self.dots[self.best_dot_index].reached_goal:
            self.min_step = self.dots[self.best_dot_index].brain.step
            print(f"Generation {self.gen}: Best reached goal in {self.min_step} steps")
    
    def natural_selection(self):
        new_dots = []
        self.set_best_dot()
        self.calculate_fitness_sum()
        
        champion = self.dots[self.best_dot_index].gimme_baby()
        champion.is_best = True
        new_dots.append(champion)
        
        for _ in range(1, len(self.dots)):
            parent = self.select_parent()
            new_dots.append(parent.gimme_baby())
        
        self.dots = new_dots
        self.gen += 1
    
    def mutate_dem_babies(self):
        for i in range(1, len(self.dots)):
            self.dots[i].brain.mutate()


# ============================================================================
# MAIN LOOP
# ============================================================================
def main():
    population = Population(POPULATION_SIZE)
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        
        screen.fill(LIGHT_BLUE)
        screen.blit(ground, (0, HEIGHT-60))
        pygame.draw.circle(screen, RED, (int(GOAL.x), int(GOAL.y)), 5)
        
        for obs in OBSTACLES:
            i=obs.x
            while i< obs.x+obs.width:
                j = obs.y
                while j< obs.y+obs.height:
                    screen.blit(scaled_image, (i, j))
                    j+= BLOCK_THICKNESS
                i+= BLOCK_THICKNESS

        

        if population.all_dots_dead():
            population.calculate_fitness()
            population.natural_selection()
            population.mutate_dem_babies()
        else:
            population.update()
            population.show(screen)
        
        font = pygame.font.Font(None, 36)
        text = font.render(f"Generation: {population.gen}", True, BLACK)
        screen.blit(text, (10, 10))
        min_steps = "not reached"
        if population.min_step != 1000:
            min_steps = population.min_step

        small_font = pygame.font.Font(None, 24)
        text = small_font.render(f"Best reached steps: {min_steps}", True, BLACK)
        screen.blit(text, (10, 40))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()