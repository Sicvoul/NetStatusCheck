import time
import urllib.request
import urllib.parse
import json
import subprocess

BASE_URL = "https://check-host.net"
HEADERS = {'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0'}

TARGETS = {
    "Мой VPN": "45.15.162.45:443",
    "Telegram": "149.154.167.50:443"
}

REQUIRED_STREAK = 10  # Сколько проверок подряд без потерь нужно для уведомления


def send_win_notify(title, text):
    # Всплывающее уведомление Windows (не тормозит работу скрипта)
    ps_script = f"""
    Add-Type -AssemblyName System.Windows.Forms
    $notify = New-Object System.Windows.Forms.NotifyIcon
    $notify.Icon = [System.Drawing.SystemIcons]::Information
    $notify.Visible = $true
    $notify.ShowBalloonTip(10000, '{title}', '{text}', [System.Windows.Forms.ToolTipIcon]::Info)
    Start-Sleep -Seconds 11
    $notify.Dispose()
    """
    subprocess.Popen(["powershell", "-WindowStyle", "Hidden", "-Command", ps_script])


def get_all_ru_nodes():
    url = BASE_URL + "/nodes/hosts"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=35) as resp:
        nodes = json.loads(resp.read().decode())['nodes']
    return [n for n, info in nodes.items() if info['location'][0] == 'ru']


def check_host(host, ru_nodes):
    encoded_host = urllib.parse.quote(host)
    nodes_param = "".join([f"&node={n}" for n in ru_nodes])
    url = BASE_URL + "/check-tcp?host=" + encoded_host + nodes_param

    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=35) as resp:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=35) as resp:
            data = json.loads(resp.read().decode())

        if 'request_id' not in data:
            raise Exception("Сайт Check-Host просит паузу (лимит запросов)")
        req_id = data['request_id']

    time.sleep(6)  # Ждём ответы от всех узлов РФ

    res_url = BASE_URL + "/check-result/" + req_id
    res_req = urllib.request.Request(res_url, headers=HEADERS)
    with urllib.request.urlopen(res_req, timeout=35) as resp:
        results = json.loads(resp.read().decode())

    ok_count = 0
    pings = []
    for node in ru_nodes:
        ans = results.get(node)
        if ans and isinstance(ans, list) and ans[0] and "time" in ans[0]:
            ok_count += 1
            pings.append(round(ans[0]["time"] * 1000))

    avg_ping = round(sum(pings) / len(pings)) if pings else 0
    return ok_count, len(ru_nodes), avg_ping

if __name__ == "__main__":
    print("Загружаю список всех российских узлов с Check-Host...")
    ru_nodes = get_all_ru_nodes()
    print(f"Найдено узлов РФ ({len(ru_nodes)} шт.): {', '.join(ru_nodes)}\n")

    streaks = {name: 0 for name in TARGETS}
    notified = {name: False for name in TARGETS}

    while True:
        for name, host in TARGETS.items():
            try:
                ok, total, ping = check_host(host, ru_nodes)
                if ok == total and total > 0:
                    streaks[name] += 1
                    print(
                        f"[OK] {name} ({host}): {ok}/{total} узлов РФ | Пинг: {ping} мс | Серия: {streaks[name]}/{REQUIRED_STREAK}")

                    if streaks[name] >= REQUIRED_STREAK and not notified[name]:
                        send_win_notify(
                            f"{name} стабильно доступен!",
                            f"Прошло {streaks[name]} проверок без потерь по всем {total} узлам РФ. Средний пинг: {ping} мс."
                        )
                        notified[name] = True
                else:
                    if streaks[name] > 0:
                        print(f"[СБРОС] {name}: серия прервалась на {streaks[name]}")
                    streaks[name] = 0
                    notified[name] = False
                    print(f"[БЛОК] {name} ({host}): доступно только {ok}/{total} узлов РФ")
            except Exception as e:
                print(f"[ОШИБКА] {name}: {e}")

        print("-" * 50)
        time.sleep(20)
