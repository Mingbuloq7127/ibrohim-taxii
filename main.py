# -*- coding: utf-8 -*-
from datetime import datetime
import os
import time
import webbrowser
import json

from kivy.app import App
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.togglebutton import ToggleButton

TARIF = 1200
TELEFON = "+998940987127"

BG = (0.94, 0.96, 1, 1)
BLUE = (0.15, 0.23, 0.50, 1)
GREEN = (0.10, 0.72, 0.42, 1)
RED = (0.88, 0.20, 0.18, 1)
PURPLE = (0.62, 0.40, 0.82, 1)
LIGHT_BLUE = (0.19, 0.55, 0.91, 1)


class IbrohimTaxiApp(App):
    def build(self):
        self.title = "IBROHIM TAXI"
        self.tarix_fayli = os.path.join(self.user_data_dir, "safarlar_tarixi.txt")

        self.mashina = "Damas"
        self.ishlayapti = False
        self.boshlanish_vaqti = None
        self.jami_vaqt = 0.0
        self.safar_boshlangan = None
        # Erkak va ayol ovozlari. Tanlov ilova qayta ochilganda ham saqlanadi.
        self.voice_settings_file = os.path.join(self.user_data_dir, "voice_settings.json")
        self.voice_gender = "male"
        try:
            if os.path.exists(self.voice_settings_file):
                with open(self.voice_settings_file, "r", encoding="utf-8") as file:
                    saved = json.load(file)
                if saved.get("gender") in ("male", "female"):
                    self.voice_gender = saved["gender"]
        except Exception:
            self.voice_gender = "male"

        self.sounds = {"male": {}, "female": {}}
        assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        for gender in ("male", "female"):
            for name in ("start", "stop", "reset"):
                filename = name + ("_female" if gender == "female" else "") + ".mp3"
                audio_path = os.path.join(assets_dir, filename)
                try:
                    self.sounds[gender][name] = SoundLoader.load(audio_path)
                except Exception:
                    self.sounds[gender][name] = None

        Window.clearcolor = BG

        asos = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(7))

        header = Label(
            text="[b]IBROHIM TAXI[/b]",
            markup=True, font_size=sp(25), color=(1, 1, 1, 1),
            size_hint_y=None, height=dp(62),
        )
        with header.canvas.before:
            from kivy.graphics import Color, Rectangle
            Color(*BLUE)
            self.header_rect = Rectangle(pos=header.pos, size=header.size)
        header.bind(pos=self._update_header, size=self._update_header)
        asos.add_widget(header)

        scroll = ScrollView(do_scroll_x=False)
        body = BoxLayout(
            orientation="vertical", spacing=dp(7), padding=(dp(5), dp(8)),
            size_hint_y=None
        )
        body.bind(minimum_height=body.setter("height"))
        scroll.add_widget(body)
        asos.add_widget(scroll)

        body.add_widget(self.section_label("QAYERDAN?"))
        self.start_input = self.text_field("Boshlanish manzili")
        body.add_widget(self.start_input)

        body.add_widget(self.section_label("QAYERGA?"))
        self.finish_input = self.text_field("Borish manzili")
        body.add_widget(self.finish_input)

        body.add_widget(self.section_label("TAXI TURINI TANLANG"))
        car_row = BoxLayout(size_hint_y=None, height=dp(43), spacing=dp(5))
        self.car_buttons = {}
        for name, color in [
            ("Damas", GREEN), ("Ekonom", LIGHT_BLUE), ("Komfort", PURPLE)
        ]:
            btn = ToggleButton(
                text=name, group="car_type", state="down" if name == "Damas" else "normal",
                background_normal="", background_down="", background_color=color,
                color=(1, 1, 1, 1), bold=True, font_size=sp(13)
            )
            btn.bind(on_release=lambda instance, n=name: self.set_car(n))
            self.car_buttons[name] = btn
            car_row.add_widget(btn)
        body.add_widget(car_row)

        body.add_widget(self.section_label("TAKSOMETR"))
        self.timer_label = Label(
            text="00:00:00", font_size=sp(29), bold=True, color=BLUE,
            size_hint_y=None, height=dp(55)
        )
        body.add_widget(self.timer_label)

        self.date_label = self.info_label("Sana: --.--.----")
        self.time_label = self.info_label("Boshlangan vaqt: --:--:--")
        body.add_widget(self.date_label)
        body.add_widget(self.time_label)

        controls = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(5))
        controls.add_widget(self.make_button("START", GREEN, self.start_timer))
        controls.add_widget(self.make_button("STOP", RED, self.stop_timer))
        controls.add_widget(self.make_button("RESET", (0.45, 0.45, 0.45, 1), self.reset_timer))
        body.add_widget(controls)

        body.add_widget(self.section_label("MASOFA (KM)"))
        self.km_input = self.text_field("Masofani kiriting")
        self.km_input.input_filter = "float"
        body.add_widget(self.km_input)

        self.price_label = Label(
            text="YO'L HAQI: 0 SO'M", font_size=sp(18), bold=True,
            color=(0.33, 0.22, 0, 1), size_hint_y=None, height=dp(53)
        )
        with self.price_label.canvas.before:
            from kivy.graphics import Color, Rectangle
            Color(1, 0.88, 0.54, 1)
            self.price_rect = Rectangle(pos=self.price_label.pos, size=self.price_label.size)
        self.price_label.bind(pos=self._update_price, size=self._update_price)
        body.add_widget(self.price_label)

        body.add_widget(self.make_button("NARXNI HISOBLASH", LIGHT_BLUE, self.calculate_price, 46))
        body.add_widget(self.make_button("SAFARNI YAKUNLASH VA TARIXGA SAQLASH", GREEN, self.save_trip, 50))
        body.add_widget(self.make_button("📋 SAFARLAR TARIXI", PURPLE, self.show_history, 46))
        body.add_widget(self.make_button("📞 TAXI GA QO'NG'IROQ QILISH", BLUE, self.call_taxi, 46))
        body.add_widget(self.make_button("⚙ SOZLASH", (0.35, 0.40, 0.55, 1), self.show_settings, 46))

        body.add_widget(Label(
            text="Telefon: +998 94 098 71 27\\nIBROHIM TAXI | Mingbuloq",
            font_size=sp(11), color=BLUE, halign="center",
            size_hint_y=None, height=dp(48)
        ))

        Clock.schedule_interval(self.update_timer, 1)
        return asos

    def _update_header(self, widget, *_):
        self.header_rect.pos = widget.pos
        self.header_rect.size = widget.size

    def _update_price(self, widget, *_):
        self.price_rect.pos = widget.pos
        self.price_rect.size = widget.size

    def section_label(self, text):
        return Label(
            text=f"[b]{text}[/b]", markup=True, color=BLUE,
            font_size=sp(13), halign="left", valign="middle",
            size_hint_y=None, height=dp(25),
            text_size=(Window.width - dp(35), None)
        )

    def info_label(self, text):
        return Label(
            text=text, color=BLUE, font_size=sp(11),
            size_hint_y=None, height=dp(23)
        )

    def text_field(self, hint):
        return TextInput(
            hint_text=hint, multiline=False, font_size=sp(15),
            size_hint_y=None, height=dp(43), padding=(dp(9), dp(10)),
            foreground_color=BLUE, cursor_color=BLUE
        )

    def make_button(self, text, color, callback, height=44):
        btn = Button(
            text=text, size_hint_y=None, height=dp(height),
            background_normal="", background_down="",
            background_color=color, color=(1, 1, 1, 1),
            bold=True, font_size=sp(13)
        )
        btn.bind(on_release=lambda *_: callback())
        return btn

    def set_car(self, name):
        self.mashina = name

    @staticmethod
    def format_time(seconds):
        seconds = int(seconds)
        return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"

    def update_timer(self, _dt):
        if self.ishlayapti and self.boshlanish_vaqti is not None:
            passed = self.jami_vaqt + time.monotonic() - self.boshlanish_vaqti
            self.timer_label.text = self.format_time(passed)

    def start_timer(self):
        if self.ishlayapti:
            return
        now = datetime.now()
        if self.jami_vaqt == 0 and self.safar_boshlangan is None:
            self.safar_boshlangan = now
            self.date_label.text = "Sana: " + now.strftime("%d.%m.%Y")
            self.time_label.text = "Boshlangan vaqt: " + now.strftime("%H:%M:%S")
        self.boshlanish_vaqti = time.monotonic()
        self.ishlayapti = True
        self.play_sound("start")

    def stop_timer(self):
        if self.ishlayapti:
            self.jami_vaqt += time.monotonic() - self.boshlanish_vaqti
            self.ishlayapti = False
            self.timer_label.text = self.format_time(self.jami_vaqt)
            self.play_sound("stop")

    def reset_timer(self):
        self.ishlayapti = False
        self.jami_vaqt = 0.0
        self.boshlanish_vaqti = None
        self.safar_boshlangan = None
        self.timer_label.text = "00:00:00"
        self.date_label.text = "Sana: --.--.----"
        self.time_label.text = "Boshlangan vaqt: --:--:--"
        self.play_sound("reset")

    def get_distance(self):
        raw = self.km_input.text.strip().replace(",", ".")
        distance = float(raw)
        if distance <= 0:
            raise ValueError
        return distance

    @staticmethod
    def money(value):
        return f"{value:,}".replace(",", " ")

    def calculate_price(self):
        try:
            distance = self.get_distance()
            price = round(distance * TARIF)
            self.price_label.text = f"YO'L HAQI: {self.money(price)} SO'M"
        except (ValueError, TypeError):
            self.message("Xatolik", "Masofani to'g'ri kiriting. Masalan: 5 yoki 5.5 km.")

    def save_trip(self):
        if not self.start_input.text.strip() or not self.finish_input.text.strip():
            self.message("Diqqat", "Qayerdan va qayerga manzillarini kiriting!")
            return
        if self.ishlayapti:
            self.message("Diqqat", "Avval STOP tugmasini bosing!")
            return
        if self.safar_boshlangan is None:
            self.message("Diqqat", "Avval START tugmasini bosing!")
            return
        try:
            distance = self.get_distance()
        except (ValueError, TypeError):
            self.message("Xatolik", "Masofani to'g'ri kiriting.")
            return

        price = round(distance * TARIF)
        details = (
            "IBROHIM TAXI\\n"
            f"Taxi: {self.mashina}\\n"
            f"Qayerdan: {self.start_input.text.strip()}\\n"
            f"Qayerga: {self.finish_input.text.strip()}\\n"
            f"Masofa: {distance:g} km\\n"
            f"Sana: {self.safar_boshlangan.strftime('%d.%m.%Y')}\\n"
            f"Boshlangan vaqt: {self.safar_boshlangan.strftime('%H:%M:%S')}\\n"
            f"Yo'l vaqti: {self.format_time(self.jami_vaqt)}\\n"
            f"Narx: {self.money(price)} so'm"
        )
        self.confirm_save(details)

    def confirm_save(self, details):
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        scroll = ScrollView()
        label = Label(
            text=details, color=BLUE, font_size=sp(14),
            halign="left", valign="top", size_hint_y=None
        )
        label.bind(width=lambda w, width: setattr(w, "text_size", (width, None)))
        label.bind(texture_size=lambda w, size: setattr(w, "height", size[1]))
        scroll.add_widget(label)
        content.add_widget(scroll)

        buttons = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8))
        popup = Popup(title="Safarni saqlash?", content=content, size_hint=(0.9, 0.75))
        buttons.add_widget(self.make_button("BEKOR", RED, popup.dismiss))
        buttons.add_widget(self.make_button("SAQLASH", GREEN, lambda: self._write_trip(details, popup)))
        content.add_widget(buttons)
        popup.open()

    def _write_trip(self, details, popup):
        try:
            with open(self.tarix_fayli, "a", encoding="utf-8") as file:
                file.write(details + "\\n" + "-" * 30 + "\\n")
        except Exception as error:
            popup.dismiss()
            self.message("Xatolik", "Tarix saqlanmadi:\\n" + str(error))
            return
        popup.dismiss()
        self.message("IBROHIM TAXI", "Safar tarixga saqlandi!")
        self.reset_timer()
        self.km_input.text = ""
        self.start_input.text = ""
        self.finish_input.text = ""
        self.price_label.text = "YO'L HAQI: 0 SO'M"

    def show_history(self):
        if os.path.exists(self.tarix_fayli):
            try:
                with open(self.tarix_fayli, "r", encoding="utf-8") as file:
                    history = file.read().strip()
            except Exception as error:
                history = "Tarixni o'qib bo'lmadi: " + str(error)
        else:
            history = "Hozircha safarlar yo'q."

        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        scroll = ScrollView()
        label = Label(
            text=history, color=BLUE, font_size=sp(13),
            halign="left", valign="top", size_hint_y=None
        )
        label.bind(width=lambda w, width: setattr(w, "text_size", (width, None)))
        label.bind(texture_size=lambda w, size: setattr(w, "height", size[1]))
        scroll.add_widget(label)
        box.add_widget(scroll)
        box.add_widget(self.make_button("YOPISH", BLUE, lambda: popup.dismiss(), 43))
        popup = Popup(title="SAFARLAR TARIXI", content=box, size_hint=(0.92, 0.82))
        popup.open()

    def show_settings(self):
        content = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        content.add_widget(Label(
            text="[b]OVOZ SOZLAMASI[/b]", markup=True,
            color=BLUE, font_size=sp(16), size_hint_y=None, height=dp(36)
        ))
        content.add_widget(Label(
            text="Ovoz turini tanlang:", color=BLUE, font_size=sp(13),
            size_hint_y=None, height=dp(28)
        ))
        voice_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.voice_male_button = self.make_button("ERKAK", BLUE, lambda: self.set_voice_gender("male"), 48)
        self.voice_female_button = self.make_button("AYOL", PURPLE, lambda: self.set_voice_gender("female"), 48)
        voice_row.add_widget(self.voice_male_button)
        voice_row.add_widget(self.voice_female_button)
        content.add_widget(voice_row)
        self.voice_status_label = Label(
            text="", color=BLUE, font_size=sp(12), size_hint_y=None, height=dp(28)
        )
        content.add_widget(self.voice_status_label)
        popup = Popup(title="SOZLASH", content=content, size_hint=(0.9, 0.42))
        content.add_widget(self.make_button("YOPISH", BLUE, popup.dismiss, 43))
        self.update_voice_settings_ui()
        popup.open()

    def set_voice_gender(self, gender):
        if gender not in ("male", "female"):
            return
        self.voice_gender = gender
        try:
            with open(self.voice_settings_file, "w", encoding="utf-8") as file:
                json.dump({"gender": gender}, file)
        except Exception as error:
            print("Ovoz sozlamasini saqlashda xatolik:", error)
        self.update_voice_settings_ui()

    def update_voice_settings_ui(self):
        if not hasattr(self, "voice_male_button"):
            return
        if self.voice_gender == "female":
            self.voice_male_button.background_color = (0.45, 0.48, 0.58, 1)
            self.voice_female_button.background_color = PURPLE
            self.voice_status_label.text = "Tanlangan ovoz: AYOL"
        else:
            self.voice_male_button.background_color = BLUE
            self.voice_female_button.background_color = (0.45, 0.48, 0.58, 1)
            self.voice_status_label.text = "Tanlangan ovoz: ERKAK"

    def play_sound(self, name):
        """Tanlangan erkak yoki ayol MP3 ovozini ijro etadi."""
        try:
            selected_sounds = self.sounds.get(self.voice_gender, {})
            sound = selected_sounds.get(name)
            # Tanlangan ovoz fayli bo'lmasa, erkak ovoziga qaytadi.
            if sound is None and self.voice_gender == "female":
                sound = self.sounds.get("male", {}).get(name)
                print("Ayol ovozi topilmadi, erkak ovozi ishlatiladi:", name)
            if sound is not None:
                sound.stop()
                sound.play()
            else:
                print("Ovoz fayli yuklanmadi:", name)
        except Exception as error:
            print("Ovoz ijrosida xatolik:", error)

    def call_taxi(self):
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            intent = Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + TELEFON))
            PythonActivity.mActivity.startActivity(intent)
        except Exception:
            try:
                webbrowser.open("tel:" + TELEFON)
            except Exception:
                self.message("Telefon", "Qo'ng'iroq oynasini ochib bo'lmadi. Raqam: " + TELEFON)

    def message(self, title, text):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=text, color=BLUE, font_size=sp(14)))
        popup = Popup(title=title, content=box, size_hint=(0.88, 0.42))
        box.add_widget(self.make_button("OK", BLUE, popup.dismiss, 42))
        popup.open()


if __name__ == "__main__":
    IbrohimTaxiApp().run()
