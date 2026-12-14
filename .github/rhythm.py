"""Public commit timing and WakaTime aggregates without a personal GitHub token."""
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


def get(url, secret):
    request = Request(url, headers={'Authorization': 'Bearer ' + os.environ[secret]})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def line(label, amount, percent):
    n = round(max(0, min(100, percent)) / 5)
    return f"{label:<19} {amount:>12}   {'█'*n}{'░'*(20-n)} {percent:>5.1f}%"


def commits():
    data = get('https://api.github.com/search/commits?q=author:12Moonlight+is:public&sort=author-date&order=desc&per_page=100', 'GH_TOKEN')
    counts = [0] * 4
    for item in data['items']:
        if item['repository']['private']:
            continue
        stamp = datetime.fromisoformat(item['commit']['author']['date'])
        hour = stamp.astimezone(ZoneInfo('Asia/Shanghai')).hour
        counts[((hour - 6) % 24) // 6] += 1
    total = sum(counts)
    if not total:
        return []
    heading = "I'm an early 🐣" if sum(counts[:2]) > total / 2 else "I'm a night owl 🦉" if sum(counts[2:]) > total / 2 else "My coding hours"
    lines = [f"**{heading}**", "", f"Latest {total} indexed public commits · Asia/Shanghai", "", "```text"]
    for name, count in zip(['🌞 Morning', '🌆 Daytime', '🌃 Evening', '🌙 Night'], counts):
        lines.append(line(name, f'{count} commits', count * 100 / total))
    return lines + ['```', '']


def weekly():
    for attempt in range(3):
        stats = get('https://wakatime.com/api/v1/users/current/stats/last_7_days', 'WAKATIME_API_KEY')['data']
        if stats.get('is_up_to_date', True) or attempt == 2:
            break
        time.sleep(6)
    lines = []
    for key, label in [('languages', '💬 Languages'), ('editors', '🔥 Editors'), ('operating_systems', '💻 Operating systems')]:
        rows = [r for r in stats.get(key, []) if r['total_seconds'] > 0]
        if rows:
            lines.append(label)
            for row in rows[:7]:
                name = re.sub(r'[^a-zA-Z0-9 .+#_()/:-]', '', row['name'])[:19]
                minutes = round(row['total_seconds'] / 60)
                duration = f'{minutes//60}h {minutes%60:02d}m' if minutes >= 60 else f'{minutes}m' if minutes else '<1m'
                lines.append(line(name, duration, row['percent']))
            lines.append('')
    print('WakaTime authenticated. Weekly activity available:', bool(lines))
    if not lines:
        return []
    return ['**📊 This week I spent my time on**', '', '```text'] + lines[:-1] + ['```']


def main():
    parts = commits() + weekly()
    if not parts:
        return
    file = Path('README.md')
    text = file.read_text()
    start, end = '<!--START_SECTION:waka-->', '<!--END_SECTION:waka-->'
    assert text.count(start) == text.count(end) == 1
    file.write_text(text.split(start)[0] + start + '\n' + '\n'.join(parts).strip() + '\n' + end + text.split(end)[1])


if __name__ == '__main__':
    main()
