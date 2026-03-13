from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.properties import (
    NumericProperty, ReferenceListProperty, ObjectProperty
)
from kivy.vector import Vector
from kivy.clock import Clock


class PongPaddle(Widget):
    score = NumericProperty(0)

    def bounce_ball(self, ball):
        if self.collide_widget(ball):
            # Точка контакта относительно центра ракетки (-1.0 до 1.0)
            offset = (ball.center_y - self.center_y) / (self.height / 2)
            
            # Инвертируем горизонтальную скорость и добавляем угол
            vx, vy = ball.velocity
            new_vx = -vx * 1.05  # небольшое ускорение при отскоке
            new_vy = vy + offset * 4  # угол зависит от точки удара
            
            # Ограничиваем вертикальную скорость
            max_vy = 12
            new_vy = max(min(new_vy, max_vy), -max_vy)
            
            ball.velocity = new_vx, new_vy


class PongBall(Widget):
    velocity_x = NumericProperty(0)
    velocity_y = NumericProperty(0)
    velocity = ReferenceListProperty(velocity_x, velocity_y)

    def move(self):
        self.pos = Vector(*self.velocity) + self.pos


class PongGame(Widget):
    ball = ObjectProperty(None)
    player1 = ObjectProperty(None)
    player2 = ObjectProperty(None)
    winner_label = ObjectProperty(None)
    restart_btn = ObjectProperty(None)
    mode_label = ObjectProperty(None)
    
    WINNING_SCORE = 10
    game_active = True
    game_mode = 'friend'  # 'friend' или 'robot'
    robot_speed = 0.08  # скорость реакции робота (0.05-0.15)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._clock_event = None  # для отслеживания планировщика

    def set_mode(self, mode):
        """Установка режима игры"""
        self.game_mode = mode
        mode_text = "ПРОТИВ РОБОТА" if mode == 'robot' else "2 ИГРОКА"
        if self.mode_label:
            self.mode_label.text = mode_text

    def serve_ball(self, vel=(4, 0)):
        self.ball.center = self.center
        self.ball.velocity = vel
        self.game_active = True

    def update(self, dt):
        if not self.game_active:
            return
            
        self.ball.move()

        # Управление роботом
        if self.game_mode == 'robot':
            self.move_robot()

        # Отскок от ракеток
        self.player1.bounce_ball(self.ball)
        self.player2.bounce_ball(self.ball)

        # Отскок от верха и низа
        if (self.ball.y < self.y) or (self.ball.top > self.top):
            self.ball.velocity_y *= -1

        # Гол — мяч ушёл за край
        if self.ball.x < self.x:
            self.player2.score += 1
            self.check_winner()
            self.serve_ball(vel=(4, 0))
        if self.ball.right > self.width:
            self.player1.score += 1
            self.check_winner()
            self.serve_ball(vel=(-4, 0))

    def move_robot(self):
        """ИИ для движения правой ракетки"""
        # Робот следит за мячом, но с задержкой
        target_y = self.ball.center_y
        
        # Если мяч движется к роботу, активнее реагируем
        if self.ball.velocity_x > 0:
            # Плавное движение к цели
            dy = target_y - self.player2.center_y
            self.player2.center_y += dy * self.robot_speed
        else:
            # Если мяч улетел, медленно возвращаемся к центру
            center_y = self.center_y
            dy = center_y - self.player2.center_y
            self.player2.center_y += dy * 0.02
        
        # Ограничиваем движение в пределах поля
        self.player2.center_y = max(
            self.player2.height / 2,
            min(self.player2.center_y, self.height - self.player2.height / 2)
        )

    def check_winner(self):
        if self.player1.score >= self.WINNING_SCORE:
            self.end_game("ИГРОК 1 ПОБЕДИЛ!")
        elif self.player2.score >= self.WINNING_SCORE:
            if self.game_mode == 'robot':
                self.end_game("РОБОТ ПОБЕДИЛ!")
            else:
                self.end_game("ИГРОК 2 ПОБЕДИЛ!")

    def end_game(self, message):
        self.game_active = False
        if self._clock_event:
            Clock.unschedule(self._clock_event)
            self._clock_event = None
        
        # Показываем сообщение о победе
        self.winner_label.text = message
        self.winner_label.opacity = 1
        self.restart_btn.opacity = 1
        self.restart_btn.disabled = False

    def restart_game(self):
        # Сбрасываем счёт
        self.player1.score = 0
        self.player2.score = 0
        
        # Скрываем экран победы
        self.winner_label.opacity = 0
        self.restart_btn.opacity = 0
        self.restart_btn.disabled = True
        
        # Перезапускаем игру
        self.serve_ball(vel=(4, 0))
        if self._clock_event is None:
            self._clock_event = Clock.schedule_interval(self.update, 1.0 / 60.0)

    def on_touch_move(self, touch):
        if not self.game_active:
            return
        
        # В режиме с роботом управляем только левой ракеткой
        if self.game_mode == 'robot':
            if touch.x < self.width / 2:
                self.player1.center_y = touch.y
        else:
            # В режиме 2 игроков - обе ракетки
            if touch.x < self.width / 3:
                self.player1.center_y = touch.y
            if touch.x > self.width - self.width / 3:
                self.player2.center_y = touch.y


class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Заголовок
        title = Label(
            text='PONG',
            font_size=80,
            bold=True,
            size_hint=(1, 0.25),
            pos_hint={'center_x': 0.5, 'top': 0.95}
        )
        self.add_widget(title)
        
        # Контейнер для кнопок
        btn_layout = BoxLayout(
            orientation='vertical',
            size_hint=(0.6, 0.5),
            pos_hint={'center_x': 0.5, 'center_y': 0.5},
            spacing=20
        )
        
        # Кнопка: 2 игрока
        friend_btn = Button(
            text='2 ИГРОКА',
            font_size=28,
        )
        friend_btn.bind(on_press=lambda x: self.select_mode('friend'))
        btn_layout.add_widget(friend_btn)
        
        # Кнопка: против робота
        robot_btn = Button(
            text='ПРОТИВ РОБОТА',
            font_size=28,
        )
        robot_btn.bind(on_press=lambda x: self.select_mode('robot'))
        btn_layout.add_widget(robot_btn)
        
        self.add_widget(btn_layout)
        
        # Кнопка выхода
        exit_btn = Button(
            text='ВЫХОД',
            font_size=20,
            size_hint=(0.3, 0.1),
            pos_hint={'center_x': 0.5, 'y': 0.05}
        )
        exit_btn.bind(on_press=self.exit_game)
        self.add_widget(exit_btn)
    
    def select_mode(self, mode):
        game_screen = self.manager.get_screen('game')
        game_screen.set_mode(mode)
        self.manager.current = 'game'
        # Запускаем подачу мяча через небольшую задержку
        Clock.schedule_once(lambda dt: game_screen.ids.game.serve_ball(), 0.1)
    
    def exit_game(self, instance):
        App.get_running_app().stop()


class GameScreen(Screen):
    def set_mode(self, mode):
        self.ids.game.set_mode(mode)
    
    def on_enter(self):
        # Запускаем обновление только если ещё не запущено
        game = self.ids.game
        if game._clock_event is None:
            game._clock_event = Clock.schedule_interval(game.update, 1.0 / 60.0)
    
    def on_leave(self):
        # Останавливаем, если есть активный планировщик
        game = self.ids.game
        if game._clock_event is not None:
            Clock.unschedule(game._clock_event)
            game._clock_event = None


class PongApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(MenuScreen(name='menu'))
        sm.add_widget(GameScreen(name='game'))
        return sm


if __name__ == '__main__':
    PongApp().run()