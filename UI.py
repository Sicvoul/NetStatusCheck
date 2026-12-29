import customtkinter as ctk
import threading
import time
import check_tg_vps
import colorsys
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")
app = ctk.CTk()
app.title("Мониторинг доступности")
app.geometry("500x600")
app.resizable(False, False)

hue = 0.0
is_running = False
dots_step = 0
def animate_bg():
    global hue
    hue += 0.004
    if hue >1.0:
        hue = 0.0

    r,g,b = colorsys.hsv_to_rgb(hue, 0.6, 0.18)
    hex_color = f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
    br, bg, bb = colorsys.hsv_to_rgb(hue, 0.85, 0.95)
    border_hex = f"#{int(br * 255):02x}{int(bg * 255):02x}{int(bb * 255):02x}"
    app.configure(fg_color=hex_color)
    title_label.configure(fg_color=hex_color)
    vpn_card.configure(border_color=border_hex)
    log_box.configure(border_color=border_hex)
    global dots_step
    if not is_running:
        dots_step += 1
        dots = "." * ((dots_step//8)%4)
        vpn_status.configure(text=f"Ожидание{dots}")
        tg_status.configure(text=f"Ожидание{dots}")
    app.after(50, animate_bg)
title_label = ctk.CTkLabel(
    master=app,
    text="Мастерски проверяем доступ",
    font=("3270SemiCondensed-Regular", 20,)
)
title_label.pack(pady=20)

vpn_card = ctk.CTkFrame( #Подложка для прогресс бара йоу
    master=app,
    fg_color="#242F3D",
    corner_radius=20,
    border_width=2,
    border_color="#2F4F4F"
)
vpn_card.pack(pady=30, padx=20, fill="x")

vpn_title = ctk.CTkLabel(master=vpn_card, text="Впн")
vpn_title.pack()
vpn_status = ctk.CTkLabel(
    master=vpn_card,
    text="Ожидание...",
    font=("Arial",14),
    text_color="gray"
)
vpn_status.pack(pady=10)

vpn_bar_label =ctk.CTkProgressBar(
    master=vpn_card,
    progress_color="#7FFFD4",
    fg_color="#2F4F4F",
    height=8
)
vpn_bar_label.pack(pady=10,padx=15,fill="x")
vpn_bar_label.set(0.3)

tg_card = ctk.CTkFrame( #Подложка для прогресс бара йоу
    master=app,
    fg_color="#17212B",
    corner_radius=20,
    border_width=2,
    border_color="#2F4F4F"
)
tg_card.pack(pady=30, padx=20, fill="x")

tg_title = ctk.CTkLabel(master=tg_card, text="Телеграмм")
tg_title.pack()
tg_status = ctk.CTkLabel(
    master=tg_card,
    text="Ожидание...",
    font=("Arial",14),
    text_color="gray"
)
tg_status.pack(pady=10)

tg_bar_label =ctk.CTkProgressBar(
    master=tg_card,
    progress_color="#2AABEE",
    fg_color="#0E1621",
    height=8
)
tg_bar_label.pack(pady=10,padx=15,fill="x")
tg_bar_label.set(0.3)

log_box = ctk.CTkTextbox(
    master=app,
    height=130,
    fg_color="#121212",
    text_color="#00FF7F",
    font=("Consolas", 12),
    corner_radius=12,
    border_width=1,
    border_color="#2F4F4F"
)
log_box.configure(state="disabled")

log_queue = []
is_typing =False
def add_log(message):
    now = time.strftime("%H:%M:%S")
    log_queue.append(f"[{now}] {message}\n")
    if not is_typing:
        type_next_log()
def type_next_log():
    global is_typing
    if not log_queue:
        is_typing = False
        return

    is_typing = True
    full_text = log_queue.pop(0)
    def type_char(index=0):
        if index < len(full_text):
            log_box.configure(state="normal")
            log_box.insert("end", full_text[index])
            log_box.see("end")
            log_box.configure(state="disabled")
            app.after(15, type_char, index +1)
        else:
            type_next_log()
    type_char()

def monitor_loop():
    add_log("Подключаюсь к Check-Host. Поиск узлов РФ...")
    ru_nodes = check_tg_vps.get_all_ru_nodes()
    add_log(f"Найдено узлов из РФ:{len(ru_nodes)}")
    vpn_streak = 0
    tg_streak = 0
    vpn_notified = False
    tg_notified = False
    while True:
        try:
            ok,total,ping = check_tg_vps.check_host("45.15.162.45:443", ru_nodes)
            if ok == total and total > 0:
                add_log(f"VPN: Доступен ({ping} мс)")
                vpn_streak += 1
                vpn_status.configure(text=f"Сервер доступен! Пинг: {ping} мс ({vpn_streak}/10)", text_color="#00FF7F")
                vpn_bar_label.set(vpn_streak / 10)

                if vpn_streak >= 10 and not vpn_notified:
                    check_tg_vps.send_win_notify("Мой VPN доступен!",f"10/10 проверок без потерь. Пинг: {ping} мс")
                    vpn_notified = True
            else:
                vpn_streak = 0
                add_log(f"VPN: Блок ({ok}/{total} узлов)")
                vpn_notified = False
                vpn_bar_label.set(0)
                vpn_status.configure(text=f"Блок: доступно {ok} из {total} узлов", text_color="#FF4500")
        except Exception as e:
            vpn_status.configure(text="Ошибка сети (Check-Host не ответил)", text_color="orange")
            add_log(f"VPN Ошибка: {e}")
        time.sleep(3)

        try:
            ok,total,ping = check_tg_vps.check_host("149.154.167.50:443", ru_nodes)
            if ok == total and total > 0:
                add_log(f"t.me: Доступен ({ping} мс)")
                tg_streak += 1
                tg_status.configure(text="Тг доступен! Пинг: {ping} мс ({tg_streak}/10)", text_color="#00FF7F")
                tg_bar_label.set(tg_streak / 10)

                if tg_streak >= 10 and not tg_notified:
                    check_tg_vps.send_win_notify("Сервера телеграмма вновь доступны!",f"10/10 проверок без потерь. Пинг: {ping} мс")
                    tg_notified = True
            else:
                tg_streak = 0
                add_log(f"t.me: Блок ({ok}/{total} узлов)")
                tg_notified = False
                tg_bar_label.set(0)
                tg_status.configure(text=f"Блок: доступно {ok} из {total} узлов", text_color="#FF4500")
        except Exception as e:
            tg_status.configure(text="Ошибка сети (Сайт проверки не ответил)", text_color="orange")
            add_log(f"Telegram Ошибка: {e}")
        time.sleep(3)
        time.sleep(20)

def button_click():
    global is_running
    is_running = True
    start_btn.configure(state="disabled", text="Мониторинг запущен...")
    vpn_status.configure(text="Проверка доступности впн запущена.",text_color="#7FFFD4")
    tg_status.configure(text="Проверка доступа к серверам тг запущена.", text_color="#7FFFD4")
    thread = threading.Thread(target=monitor_loop, daemon=True)
    thread.start()

btn_frame = ctk.CTkFrame(master=app, fg_color="transparent")
btn_frame.pack(pady=15)

start_btn = ctk.CTkButton(
    master=btn_frame,
    text="Запустить!",
    fg_color="#2F4F4F",
    hover_color="#808080",
    corner_radius=10,
    command=button_click
)
start_btn.pack(side="left", padx=10)
exit_btn = ctk.CTkButton(
    master=btn_frame,
    text="Выход",
    fg_color="#8B0000",
    hover_color="#B22222",
    corner_radius=10,
    width=110,
    command=app.destroy
)
exit_btn.pack(side="right", padx=10)


log_box.pack(pady=10, padx=20, fill="x")
log_box.configure(state="disabled")
animate_bg()
app.mainloop()