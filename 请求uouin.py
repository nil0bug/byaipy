#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
CloudFlare优选IP提取脚本（带过滤）
从 https://api.uouin.com/cloudflare.html 获取数据，
解析HTML表格，提取IP、线路、速度，根据延迟和速度阈值过滤，
输出格式：[ip:443#线路-速度]
需要安装依赖
pip install requests beautifulsoup4
"""

import requests
from bs4 import BeautifulSoup
import re

# ========== 用户可调参数 ==========
DELAY_LIMIT = 200   # 延迟阈值（毫秒），保留延迟小于等于此值的IP
SPEED_LIMIT = 1     # 速度阈值（MB/s），保留速度大于等于此值的IP
# ==================================

def fetch_cloudflare_data():
    url = "https://api.uouin.com/cloudflare.html"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 6.1; WOW64; rv:46.0) Gecko/20100101 Firefox/46.0"
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        print(f"请求失败: {e}")
        return None

def parse_delay(delay_str):
    """提取延迟数值（毫秒）"""
    if not delay_str:
        return None
    match = re.search(r'([\d.]+)', delay_str)
    if match:
        return float(match.group(1))
    return None

def parse_speed(speed_str):
    """提取速度数值（MB/s）"""
    if not speed_str:
        return None
    match = re.search(r'([\d.]+)', speed_str)
    if match:
        return float(match.group(1))
    return None

def parse_ip_speed(html):
    soup = BeautifulSoup(html, 'html.parser')
    table = soup.find('table')
    if not table:
        print("未找到表格")
        return []
    tbody = table.find('tbody')
    if not tbody:
        tbody = table
    rows = tbody.find_all('tr')
    
    results = []
    for row in rows:
        cols = row.find_all(['td', 'th'])
        if len(cols) < 6:  # 至少要有IP、线路、延迟、速度
            continue
        # 列索引：0序号，1线路，2IP，3丢包，4延迟，5速度，6带宽，7Colo，8时间
        line = cols[1].get_text(strip=True)
        ip = cols[2].get_text(strip=True)
        delay_str = cols[4].get_text(strip=True)
        speed_str = cols[5].get_text(strip=True)
        
        if not ip or not line or not delay_str or not speed_str:
            continue
        if delay_str == '-' or speed_str == '-':
            continue
        
        delay_val = parse_delay(delay_str)
        speed_val = parse_speed(speed_str)
        if delay_val is None or speed_val is None:
            continue
        
        # 过滤
        if delay_val > DELAY_LIMIT or speed_val < SPEED_LIMIT:
            continue
        
        results.append(f"{ip}:443#{line}-{speed_str}")
    return results

def main():
    html = fetch_cloudflare_data()
    if not html:
        return
    items = parse_ip_speed(html)
    if not items:
        print("未提取到符合条件的数据")
        return
    with open("ip_uouin.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(items))
    print(f"成功提取 {len(items)} 条记录（过滤后），已保存到 ip_uouin.txt")

if __name__ == "__main__":
    main()