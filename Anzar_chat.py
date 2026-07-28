from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.button import MDRaisedButton, MDIconButton
from kivymd.uix.textfield import MDTextField
from kivymd.uix.label import MDLabel
from kivymd.uix.card import MDCard
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.filemanager import MDFileManager
from kivy.uix.image import Image as CoreImage
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse, Triangle
from kivy.animation import Animation
from kivy.utils import platform
from kivy.core.audio import SoundLoader
from datetime import datetime
import os
import requests
import threading
import time
import json
import shutil
import secrets

if platform == 'android':
    from jnius import autoclass
    MediaRecorder = autoclass('android.media.MediaRecorder')
    MediaPlayer = autoclass('android.media.MediaPlayer')
else:
    try:
        from plyer import audio
    except ImportError:
        audio = None

from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2
import hashlib
import base64


class Localization:
    def __init__(self, default_lang="en"):
        self.current_lang = default_lang
        self.translations = {
            "en": {
                "app_title": "Anzar Chat",
                "login_title": "Anzar Chat",
                "username_hint": "Username",
                "password_hint": "Password",
                "login_btn": "CONNECT TO WORLD",
                "profile_title": "Setup Profile",
                "bio_hint": "Enter your bio or description...",
                "select_photo": "Choose Profile Picture",
                "save_profile": "START CHATTING",
                "type_msg": "Message...",
                "voice_note": "Voice Note",
                "online": "online",
                "typing": "is typing...",
                "error_empty": "Please enter both username and password!",
                "error_login": "Wrong Username or Password!"
            }
        }

    def get(self, key):
        return self.translations.get(self.current_lang, self.translations["en"]).get(key, key)


loc = Localization("en")


class AES256Cipher:
    def __init__(self, secret_key=None):
        if secret_key is None:
            secret_key = os.environ.get("ANZAR_SECRET_KEY", "CyberSocialMasterKey_Secure_2026")
        
        salt = b'Anzar_Secure_Salt_2026'
        self.key = PBKDF2(secret_key, salt, dkLen=32, count=100000)

    def encrypt(self, raw_text):
        try:
            text_bytes = raw_text.encode('utf-8')
            cipher = AES.new(self.key, AES.MODE_GCM)
            ciphertext, tag = cipher.encrypt_and_digest(text_bytes)
            
            result = cipher.nonce + tag + ciphertext
            return base64.b64encode(result).decode('utf-8')
        except Exception as e:
            print(f"Encryption Error: {e}")
            return "[ENCRYPTION_FAILED]"

    def decrypt(self, cipher_text):
        try:
            raw_data = base64.b64decode(cipher_text.encode('utf-8'))
            
            nonce = raw_data[:16]
            tag = raw_data[16:32]
            ciphertext = raw_data[32:]
            
            cipher = AES.new(self.key, AES.MODE_GCM, nonce=nonce)
            decrypted_data = cipher.decrypt_and_verify(ciphertext, tag)
            return decrypted_data.decode('utf-8')
        except ValueError:
            return "[تحذير: رسالة مزيفة أو تم التلاعب بها]"
        except Exception as e:
            print(f"Decryption Error: {e}")
            return "[خطأ في فك التشفير]"


class RaindropWidget(MDCard):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)
        self.md_bg_color = [0, 0, 0, 0]
        self.elevation = 0
        
        with self.canvas:
            Color(0.2, 0.7, 1, 1)
            self.triangle = Triangle()
            self.circle = Ellipse()
            
            Color(0.85, 0.95, 1, 0.8)
            self.shine = Ellipse()
            
        self.bind(pos=self.update_graphics, size=self.update_graphics)

    def update_graphics(self, *args):
        ox, oy = self.pos
        w, h = self.width, self.height
        cx = ox + w / 2
        cy = oy + h / 2
        drop_w = w * 0.5
        drop_h = h * 0.65
        
        self.triangle.points = [
            cx, cy + drop_h * 0.55, 
            cx - drop_w * 0.5, cy - drop_h * 0.05, 
            cx + drop_w * 0.5, cy - drop_h * 0.05
        ]
        self.circle.pos = (cx - drop_w * 0.5, cy - drop_h * 0.5)
        self.circle.size = (drop_w, drop_w)
        self.shine.pos = (cx - drop_w * 0.15, cy - drop_h * 0.15)
        self.shine.size = (drop_w * 0.3, drop_w * 0.3)


class LoginScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        app = MDApp.get_running_app()
        self.db_file = os.path.join(app.user_data_dir if app else os.getcwd(), "anzar_user_cred.json")
        self.crypto = AES256Cipher()
        
        with self.canvas.before:
            Color(0.09, 0.13, 0.18, 1)
            self.bg_rect = Rectangle(size=Window.size, pos=(0, 0))
        Window.bind(size=self._update_bg)

        self.layout = MDBoxLayout(orientation='vertical', padding=dp(25), spacing=dp(20))
        
        self.logo_card = MDCard(
            orientation='vertical',
            size_hint=(None, None),
            size=(dp(100), dp(100)),
            pos_hint={'center_x': 0.5},
            elevation=4,
            radius=[24, 24, 24, 24],
            md_bg_color=[0.16, 0.32, 0.53, 1]
        )
        self.logo_card.add_widget(RaindropWidget())
        self.layout.add_widget(self.logo_card)

        self.card = MDCard(
            orientation='vertical',
            padding=dp(20),
            spacing=dp(15),
            size_hint=(1, None),
            height=dp(360),
            elevation=3,
            radius=[16, 16, 16, 16],
            md_bg_color=[0.14, 0.19, 0.26, 0.95]
        )
        
        self.title_label = MDLabel(text=loc.get("login_title"), font_style="H5", halign="center", bold=True, theme_text_color="Custom", text_color=(1, 1, 1, 1))
        self.card.add_widget(self.title_label)
        
        self.user_input = MDTextField(hint_text=loc.get("username_hint"), mode="fill")
        self.card.add_widget(self.user_input)
        
        self.pass_input = MDTextField(hint_text=loc.get("password_hint"), password=True, mode="fill")
        self.card.add_widget(self.pass_input)
        
        self.error_label = MDLabel(text="", font_style="Caption", theme_text_color="Error", halign="center")
        self.card.add_widget(self.error_label)
        
        self.btn_login = MDRaisedButton(text=loc.get("login_btn"), size_hint=(1, None), height=dp(48), on_release=self.verify_and_login)
        self.card.add_widget(self.btn_login)
        
        self.layout.add_widget(self.card)
        self.layout.add_widget(MDBoxLayout()) 
        self.add_widget(self.layout)

    def on_enter(self):
        anim = Animation(size=(dp(112), dp(112)), duration=1.5, t='in_out_sine') + \
               Animation(size=(dp(100), dp(100)), duration=1.5, t='in_out_sine')
        anim.repeat = True
        anim.start(self.logo_card)

    def _update_bg(self, instance, value):
        self.bg_rect.size = Window.size

    def verify_and_login(self, instance):
        username = self.user_input.text.strip()
        password = self.pass_input.text.strip()
        
        if not username or not password:
            self.error_label.text = loc.get("error_empty")
            return

        app = MDApp.get_running_app()
        app.current_user = username
        
        try:
            hashed_password = hashlib.sha256((password + "local_salt").encode('utf-8')).hexdigest()
            with open(self.db_file, "w") as f:
                json.dump({"username": username, "password_hash": hashed_password}, f)
        except Exception as e:
            print(f"File Error: {e}")

        self.error_label.text = ""
        
        avatar_dest = os.path.join(app.user_data_dir, f"{username}_avatar.png")
        if os.path.exists(avatar_dest):
            chat_screen = self.manager.get_screen("chat")
            chat_screen.update_title(app.current_user)
            chat_screen.start_threads()
            self.manager.current = "chat"
        else:
            self.manager.current = "profile_setup"


class ProfileSetupScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        app = MDApp.get_running_app()
        self.selected_image_path = ""
        
        with self.canvas.before:
            Color(0.09, 0.13, 0.18, 1)
            self.bg_rect = Rectangle(size=Window.size, pos=(0, 0))
        Window.bind(size=self._update_bg)

        self.file_manager = MDFileManager(
            exit_manager=self.exit_manager,
            select_path=self.select_path,
            preview=True
        )

        layout = MDBoxLayout(orientation='vertical', padding=dp(30), spacing=dp(20))
        
        title = MDLabel(text=loc.get("profile_title"), font_style="H5", halign="center", bold=True, theme_text_color="Custom", text_color=(1, 1, 1, 1), size_hint_y=None, height=dp(50))
        layout.add_widget(title)

        self.avatar_card = MDCard(
            size_hint=(None, None),
            size=(dp(120), dp(120)),
            pos_hint={'center_x': 0.5},
            radius=[dp(60), dp(60), dp(60), dp(60)],
            elevation=2,
            md_bg_color=[0.16, 0.32, 0.53, 1]
        )
        
        icon_layout = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, 1),
            pos_hint={'center_x': 0.5, 'center_y': 0.5}
        )
        
        avatar_btn = MDIconButton(
            icon="camera-plus",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            pos_hint={'center_x': 0.5, 'center_y': 0.5},
            on_release=self.open_file_manager
        )
        
        icon_layout.add_widget(MDBoxLayout())
        icon_layout.add_widget(avatar_btn)
        icon_layout.add_widget(MDBoxLayout())
        
        self.avatar_card.add_widget(icon_layout)
        layout.add_widget(self.avatar_card)

        self.bio_input = MDTextField(
            hint_text=loc.get("bio_hint"),
            mode="fill",
            multiline=True,
            size_hint_y=None,
            height=dp(100)
        )
        layout.add_widget(self.bio_input)

        save_btn = MDRaisedButton(
            text=loc.get("save_profile"),
            size_hint=(1, None),
            height=dp(48),
            on_release=self.proceed_to_chat
        )
        layout.add_widget(save_btn)
        
        layout.add_widget(MDBoxLayout())
        self.add_widget(layout)

    def _update_bg(self, instance, value):
        self.bg_rect.size = Window.size

    def open_file_manager(self, instance):
        if platform == 'android':
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE])
            except Exception:
                pass
        primary_storage = "/storage/emulated/0" if platform == 'android' else "/"
        self.file_manager.show(primary_storage)

    def select_path(self, path):
        self.file_manager.close()
        self.selected_image_path = path
        app = MDApp.get_running_app()
        if app.current_user:
            try:
                avatar_dest = os.path.join(app.user_data_dir, f"{app.current_user}_avatar.png")
                shutil.copy(path, avatar_dest)
                self.avatar_card.clear_widgets()
                self.avatar_card.md_bg_color = [1, 1, 1, 1]
                img = CoreImage(source=avatar_dest, allow_stretch=True, keep_ratio=False)
                self.avatar_card.add_widget(img)
            except Exception as e:
                print(f"Error saving avatar: {e}")

    def exit_manager(self, *args):
        self.file_manager.close()

    def proceed_to_chat(self, instance):
        app = MDApp.get_running_app()
        chat_screen = self.manager.get_screen("chat")
        chat_screen.update_title(app.current_user)
        chat_screen.start_threads()
        self.manager.current = "chat"


class ChatScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        self.crypto = AES256Cipher()
        self.server_url = "https://mohamed111k.pythonanywhere.com"
        self.running = False
        self.last_message_count = 0
        self.typing_sent = False
        self.is_recording = False
        self.selecting_avatar = False
        
        self.file_manager = MDFileManager(
            exit_manager=self.exit_manager,
            select_path=self.select_path,
            preview=True
        )
        
        app_dir = MDApp.get_running_app().user_data_dir if MDApp.get_running_app() else os.getcwd()
        self.audio_file_path = os.path.join(app_dir, 'voice_note.3gp')
        self.android_recorder = None
        
        with self.canvas.before:
            Color(0.05, 0.09, 0.13, 1)
            self.bg_rect = Rectangle(size=Window.size, pos=(0, 0))
        Window.bind(size=self._update_chat_bg)

        main_layout = MDBoxLayout(orientation='vertical')
        
        self.toolbar = MDTopAppBar(
            right_action_items=[
                ["account-circle", lambda x: self.change_avatar_dialog()],
                ["logout", lambda x: self.go_back()]
            ],
            md_bg_color=[0.09, 0.13, 0.17, 1],
            elevation=1
        )
        
        self.title_label_widget = MDLabel(
            text=loc.get("app_title"),
            font_style="H6",
            halign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            bold=True
        )
        self.toolbar.add_widget(self.title_label_widget)
        
        main_layout.add_widget(self.toolbar)
        
        self.scroll = MDScrollView(bar_width=dp(4), do_scroll_x=False)
        self.chat_list = MDBoxLayout(
            orientation='vertical',
            spacing=dp(12),
            padding=dp(12),
            size_hint_y=None
        )
        self.chat_list.bind(minimum_height=self.chat_list.setter('height'))
        self.scroll.add_widget(self.chat_list)
        main_layout.add_widget(self.scroll)
        
        bottom_bar = MDBoxLayout(orientation='horizontal', padding=dp(8), spacing=dp(6), size_hint_y=None, height=dp(65), md_bg_color=[0.09, 0.13, 0.17, 1])
        
        attach_btn = MDIconButton(
            icon="paperclip",
            theme_text_color="Custom",
            text_color=[0.5, 0.6, 0.7, 1],
            on_release=self.attach_file,
            size_hint_x=None,
            width=dp(40)
        )
        bottom_bar.add_widget(attach_btn)
        
        self.msg_input = MDTextField(
            hint_text=loc.get("type_msg"),
            mode="round",
            fill_color_normal=[0.14, 0.19, 0.26, 1],
            fill_color_focus=[0.17, 0.23, 0.31, 1],
            text_color_normal=[1, 1, 1, 1],
            text_color_focus=[1, 1, 1, 1],
            size_hint_x=0.64,
            multiline=False
        )
        self.msg_input.bind(text=self.on_text_changed)
        self.msg_input.bind(on_text_validate=self.send_message)
        bottom_bar.add_widget(self.msg_input)
        
        self.mic_btn = MDIconButton(
            icon="microphone",
            theme_text_color="Custom",
            text_color=[0.3, 0.65, 0.95, 1],
            on_release=self.toggle_voice_record,
            size_hint_x=None,
            width=dp(40)
        )
        bottom_bar.add_widget(self.mic_btn)
        
        send_btn = MDIconButton(
            icon="send",
            theme_text_color="Custom",
            text_color=[0.3, 0.65, 0.95, 1],
            on_release=self.send_message,
            size_hint_x=None,
            width=dp(40)
        )
        bottom_bar.add_widget(send_btn)
        
        main_layout.add_widget(bottom_bar)
        self.add_widget(main_layout)

    def _update_chat_bg(self, instance, value):
        self.bg_rect.size = Window.size

    def update_title(self, username):
        self.toolbar.md_bg_color = [0.09, 0.13, 0.17, 1]
        self.title_label_widget.text = loc.get("app_title")

    def start_threads(self):
        self.running = True
        threading.Thread(target=self.fetch_loop, daemon=True).start()
        threading.Thread(target=self.fetch_typing_loop, daemon=True).start()

    def on_text_changed(self, instance, value):
        app = MDApp.get_running_app()
        if not app.current_user:
            return
        is_typing = len(value.strip()) > 0
        if is_typing != self.typing_sent:
            self.typing_sent = is_typing
            threading.Thread(target=self.send_typing_status, args=(is_typing,), daemon=True).start()

    def send_typing_status(self, is_typing):
        app = MDApp.get_running_app()
        try:
            requests.post(f"{self.server_url}/typing", json={'user': app.current_user, 'is_typing': is_typing}, timeout=2)
        except requests.exceptions.RequestException as e:
            print(f"Network Error in typing status: {e}")

    def fetch_typing_loop(self):
        app = MDApp.get_running_app()
        while self.running:
            try:
                res = requests.get(f"{self.server_url}/get_typing", timeout=2)
                if res.status_code == 200:
                    data = res.json()
                    other_user = data.get('user')
                    is_typing = data.get('is_typing')
                    if other_user and other_user != app.current_user and is_typing:
                        Clock.schedule_once(lambda x: self.set_typing_title(f"{other_user} {loc.get('typing')}"))
                    else:
                        Clock.schedule_once(lambda x: self.update_title(app.current_user))
            except Exception:
                pass
            time.sleep(1.5)

    def set_typing_title(self, text):
        self.title_label_widget.text = text

    def fetch_loop(self):
        while self.running:
            try:
                response = requests.get(f"{self.server_url}/get", timeout=3)
                if response.status_code == 200:
                    data = response.json()
                    if len(data) > self.last_message_count:
                        new_msgs = data[self.last_message_count:]
                        self.last_message_count = len(data)
                        
                        for item in new_msgs:
                            sender = item.get('sender')
                            encrypted_msg = item.get('message')
                            msg_time = item.get('time')
                            if not msg_time:
                                msg_time = datetime.now().strftime("%I:%M %p")
                                item['time'] = msg_time
                                
                            decrypted_text = self.crypto.decrypt(encrypted_msg)
                            
                            app = MDApp.get_running_app()
                            is_me = (sender == app.current_user)
                            if not is_me:
                                Clock.schedule_once(lambda x, s=sender, m=decrypted_text, t=msg_time, me=is_me: self.add_bubble(s, m, t, me))
            except Exception:
                pass
            time.sleep(2)

    def play_recorded_audio(self, instance):
        if os.path.exists(self.audio_file_path):
            try:
                if platform == 'android':
                    media_player = MediaPlayer()
                    media_player.setDataSource(self.audio_file_path)
                    media_player.prepare()
                    media_player.start()
                else:
                    sound = SoundLoader.load(self.audio_file_path)
                    if sound:
                        sound.play()
            except Exception as e:
                print(f"Error playing sound: {e}")

    def add_bubble(self, sender, text, time_str, is_me):
        row_layout = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, None),
            spacing=dp(8),
            padding=[dp(8), dp(4), dp(8), dp(4)]
        )

        app = MDApp.get_running_app()
        user_avatar_path = os.path.join(app.user_data_dir, f"{sender}_avatar.png") if app else ""

        avatar_card = MDCard(
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            radius=[dp(18), dp(18), dp(18), dp(18)],
            elevation=1,
            pos_hint={'bottom': 0}
        )

        if os.path.exists(user_avatar_path):
            avatar_card.md_bg_color = [1, 1, 1, 1]
            img = CoreImage(source=user_avatar_path, allow_stretch=True, keep_ratio=False)
            avatar_card.add_widget(img)
        else:
            avatar_card.md_bg_color = [0.25, 0.45, 0.65, 1]
            initial_letter = sender[0].upper() if sender else "U"
            avatar_label = MDLabel(
                text=initial_letter,
                halign="center",
                valign="middle",
                bold=True,
                theme_text_color="Custom",
                text_color=(1, 1, 1, 1)
            )
            avatar_card.add_widget(avatar_label)

        bg_color = [0.17, 0.32, 0.47, 1] if is_me else [0.11, 0.16, 0.22, 1]
        radius_val = [dp(12), dp(12), dp(2), dp(12)] if is_me else [dp(12), dp(12), dp(12), dp(2)]

        msg_card = MDCard(
            orientation='vertical',
            size_hint=(None, None),
            width=dp(240),
            adaptive_height=True,
            padding=[dp(12), dp(8), dp(12), dp(6)],
            spacing=dp(4),
            radius=radius_val,
            md_bg_color=bg_color,
            elevation=1
        )
        
        name_prefix = "Me" if is_me else sender
        name_color = (0.4, 0.75, 1, 1) if not is_me else (0.8, 0.9, 1, 0.9)
        
        name_label = MDLabel(text=name_prefix, font_style="Caption", theme_text_color="Custom", text_color=name_color, bold=True, size_hint_y=None, height=dp(16))
        msg_card.add_widget(name_label)
            
        if text.startswith("[AUDIO_MSG]"):
            audio_box = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(36), spacing=dp(8))
            play_btn = MDIconButton(icon="play-circle", theme_text_color="Custom", text_color=(1, 1, 1, 1), pos_hint={"center_y": 0.5}, size_hint_x=None, width=dp(34), on_release=self.play_recorded_audio)
            audio_lbl = MDLabel(text=loc.get("voice_note"), font_style="Body1", theme_text_color="Custom", text_color=(1, 1, 1, 1), pos_hint={"center_y": 0.5})
            audio_box.add_widget(play_btn)
            audio_box.add_widget(audio_lbl)
            msg_card.add_widget(audio_box)
        elif text.startswith("[FILE_MSG]"):
            filename = text.replace("[FILE_MSG]", "")
            file_box = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(32), spacing=dp(6))
            file_icon = MDIconButton(icon="file-document-outline", theme_text_color="Custom", text_color=(1, 1, 1, 1), pos_hint={"center_y": 0.5}, size_hint_x=None, width=dp(28))
            file_lbl = MDLabel(text=filename, font_style="Body2", theme_text_color="Custom", text_color=(1, 1, 1, 1), pos_hint={"center_y": 0.5})
            file_box.add_widget(file_icon)
            file_box.add_widget(file_lbl)
            msg_card.add_widget(file_box)
        else:
            text_label = MDLabel(
                text=text, 
                font_style="Body1", 
                theme_text_color="Custom", 
                text_color=(1, 1, 1, 1), 
                size_hint_y=None,
                adaptive_height=True
            )
            msg_card.add_widget(text_label)
            
        status_text = " • Sent" if is_me else " • Received"
        time_label = MDLabel(text=f"{time_str}{status_text}", font_style="Caption", theme_text_color="Custom", text_color=(0.6, 0.85, 0.6, 1) if is_me else (0.6, 0.65, 0.75, 0.7), halign="right", size_hint_y=None, height=dp(14))
        msg_card.add_widget(time_label)

        bubble_wrapper = MDBoxLayout(orientation='vertical', size_hint=(None, None), width=dp(240), adaptive_height=True, spacing=dp(2))
        bubble_wrapper.add_widget(msg_card)

        delete_btn = MDIconButton(
            icon="trash-can-outline",
            theme_text_color="Custom",
            text_color=[0.9, 0.3, 0.3, 1],
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            pos_hint={'center_x': 0.5}
        )
        delete_btn.opacity = 0
        delete_btn.disabled = True
        delete_btn.size_hint_y = None
        delete_btn.height = 0
        
        if is_me:
            msg_card.bind(on_release=lambda x: self.toggle_delete_button(delete_btn))
            delete_btn.bind(on_release=lambda x: self.delete_bubble(row_layout))
            bubble_wrapper.add_widget(delete_btn)

        if is_me:
            row_layout.add_widget(MDBoxLayout())
            row_layout.add_widget(bubble_wrapper)
            row_layout.add_widget(avatar_card)
        else:
            row_layout.add_widget(avatar_card)
            row_layout.add_widget(bubble_wrapper)
            row_layout.add_widget(MDBoxLayout())
            
        bubble_wrapper.bind(height=lambda instance, val: setattr(row_layout, 'height', val + dp(12)))
        row_layout.height = bubble_wrapper.height + dp(12)
        
        self.chat_list.add_widget(row_layout)
        Clock.schedule_once(lambda x: setattr(self.scroll, 'scroll_y', 0), 0.1)

    def toggle_delete_button(self, delete_btn):
        if delete_btn.opacity == 0:
            delete_btn.opacity = 1
            delete_btn.disabled = False
            delete_btn.size_hint_y = None
            delete_btn.height = dp(36)
        else:
            delete_btn.opacity = 0
            delete_btn.disabled = True
            delete_btn.size_hint_y = None
            delete_btn.height = 0

    def delete_bubble(self, row_layout):
        if row_layout in self.chat_list.children:
            self.chat_list.remove_widget(row_layout)

    def change_avatar_dialog(self):
        self.selecting_avatar = True
        if platform == 'android':
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE])
            except Exception:
                pass
        
        primary_storage = "/storage/emulated/0" if platform == 'android' else "/"
        self.file_manager.show(primary_storage)

    def send_message(self, instance):
        raw_text = self.msg_input.text.strip()
        
        if not raw_text or len(raw_text) > 2000:
            print("الرسالة فارغة أو تتجاوز الحد المسموح (2000 حرف).")
            return 
            
        app = MDApp.get_running_app()
        if raw_text and app.current_user:
            time_now = datetime.now().strftime("%I:%M %p")
            self.add_bubble(app.current_user, raw_text, time_now, True)
            self.msg_input.text = ""
            
            def send_thread():
                try:
                    encrypted_payload = self.crypto.encrypt(raw_text)
                    payload = {'sender': app.current_user, 'message': encrypted_payload, 'time': time_now}
                    requests.post(f"{self.server_url}/send", json=payload, timeout=3)
                    self.send_typing_status(False)
                except Exception:
                    pass
            threading.Thread(target=send_thread, daemon=True).start()

    def attach_file(self, instance):
        self.selecting_avatar = False
        if platform == 'android':
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE])
            except Exception:
                pass
        
        primary_storage = "/storage/emulated/0" if platform == 'android' else "/"
        self.file_manager.show(primary_storage)

    def select_path(self, path):
        self.exit_manager()
        app = MDApp.get_running_app()
        if not app.current_user:
            return

        if self.selecting_avatar:
            try:
                avatar_dest = os.path.join(app.user_data_dir, f"{app.current_user}_avatar.png")
                shutil.copy(path, avatar_dest)
                self.selecting_avatar = False
            except Exception as e:
                print(f"Error saving avatar: {e}")
        else:
            filename = os.path.basename(path)
            file_tag = f"[FILE_MSG] {filename}"
            time_now = datetime.now().strftime("%I:%M %p")
            
            self.add_bubble(app.current_user, file_tag, time_now, True)
            
            def send_file_thread():
                try:
                    encrypted_payload = self.crypto.encrypt(file_tag)
                    payload = {'sender': app.current_user, 'message': encrypted_payload, 'time': time_now}
                    requests.post(f"{self.server_url}/send", json=payload, timeout=3)
                except Exception as e:
                    print(f"Error sending file: {e}")
            threading.Thread(target=send_file_thread, daemon=True).start()

    def exit_manager(self, *args):
        self.file_manager.close()

    def toggle_voice_record(self, instance):
        app = MDApp.get_running_app()
        if not self.is_recording:
            self.is_recording = True
            self.mic_btn.icon = "stop-circle"
            self.mic_btn.text_color = [0.95, 0.3, 0.3, 1]
            self.title_label_widget.text = "Recording audio..."
            try:
                if platform == 'android':
                    self.android_recorder = MediaRecorder()
                    self.android_recorder.setAudioSource(MediaRecorder.AudioSource.MIC)
                    self.android_recorder.setOutputFormat(MediaRecorder.OutputFormat.THREE_GPP)
                    self.android_recorder.setAudioEncoder(MediaRecorder.AudioEncoder.AMR_NB)
                    self.android_recorder.setOutputFile(self.audio_file_path)
                    self.android_recorder.prepare()
                    self.android_recorder.start()
                elif audio:
                    audio.file_path = self.audio_file_path
                    audio.start()
            except Exception as e:
                print(e)
        else:
            self.is_recording = False
            self.mic_btn.icon = "microphone"
            self.mic_btn.text_color = [0.3, 0.65, 0.95, 1]
            self.update_title(app.current_user)
            try:
                if platform == 'android' and self.android_recorder:
                    self.android_recorder.stop()
                    self.android_recorder.release()
                    self.android_recorder = None
                elif audio:
                    audio.stop()
            except Exception as e:
                print(e)
            
            type_tag = "[AUDIO_MSG]"
            time_now = datetime.now().strftime("%I:%M %p")
            self.add_bubble(app.current_user, type_tag, time_now, True)
            
            def send_audio_thread():
                try:
                    encrypted_payload = self.crypto.encrypt(type_tag)
                    payload = {'sender': app.current_user, 'message': encrypted_payload, 'time': time_now}
                    requests.post(f"{self.server_url}/send", json=payload, timeout=3)
                except Exception:
                    pass
            threading.Thread(target=send_audio_thread, daemon=True).start()

    def go_back(self):
        self.running = False
        db_file = os.path.join(MDApp.get_running_app().user_data_dir, "anzar_user_cred.json")
        if os.path.exists(db_file):
            try:
                os.remove(db_file)
            except Exception:
                pass
        self.manager.current = "login"


class CyberSocialApp(MDApp):
    current_user = ""

    def build(self):
        Window.softinput_mode = "below_target"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Blue"
        
        sm = MDScreenManager()
        
        login_screen = LoginScreen(name="login")
        profile_screen = ProfileSetupScreen(name="profile_setup")
        chat_screen = ChatScreen(name="chat")
        
        sm.add_widget(login_screen)
        sm.add_widget(profile_screen)
        sm.add_widget(chat_screen)
        
        sm.current = "login"
            
        return sm


if __name__ == "__main__":
    CyberSocialApp().run()
