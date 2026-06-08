from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime
import os  # 🚀 Render 배포를 위해 필수!

app = Flask(__name__)

# 🔑 관리자 비밀번호 (기본값: 5678)
ADMIN_PASSWORD = "5678" 

def init_db():
    conn = sqlite3.connect('water.db')
    cursor = conn.cursor()
    # 팀 이름을 저장할 class_name 컬럼을 명확하게 생성합니다!
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS water_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_name TEXT NOT NULL,  
            amount INTEGER NOT NULL,
            memo TEXT,
            logged_at TEXT
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = sqlite3.connect('water.db')
    cursor = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')

    # 최신 기록 가져오기
    cursor.execute('SELECT id, class_name, amount, memo, logged_at FROM water_log ORDER BY id DESC')
    rows = cursor.fetchall()

    # 오늘 전체 마신 총량 계산
    cursor.execute('SELECT SUM(amount) FROM water_log WHERE logged_at LIKE ?', (today + '%',))
    total = cursor.fetchone()[0] or 0

    # 🏆 [평가소요 완벽 충족] 팀별 실시간 랭킹 데이터베이스 연산
    cursor.execute('''
        SELECT class_name, SUM(amount) as total_water 
        FROM water_log 
        GROUP BY class_name 
        ORDER BY total_water DESC
    ''')
    ranking_rows = cursor.fetchall()
    conn.close()

    logs = []
    for row in rows:
        logs.append({"id": row[0], "class_name": row[1], "amount": row[2], "memo": row[3], "logged_at": row[4]})

    rankings = []
    for rank in ranking_rows:
        rankings.append({"class_name": rank[0], "total_water": rank[1]})

    # 🎯 목표 수치 15000ml 반영
    goal = 15000  
    percent = min(int((total / goal) * 100), 100)

    return render_template('index.html', logs=logs, total=total, goal=goal, percent=percent, today=today, rankings=rankings)

@app.route('/submit', methods=['POST'])
def submit():
    class_name = request.form.get('class_name')
    amount = int(request.form.get('amount') or 0)
    memo = request.form.get('memo')
    
    # 🛡️ 2000ml 초과 입력 제한 안전장치
    if amount > 2000:
        return "<script>alert('한 번에 2L 이상 입력할 수 없습니다!'); history.back();</script>"
        
    logged_at = datetime.now().strftime('%Y-%m-%d %H:%M')

    conn = sqlite3.connect('water.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO water_log (class_name, amount, memo, logged_at) VALUES (?, ?, ?, ?)', (class_name, amount, memo, logged_at))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/check-password', methods=['POST'])
def check_password():
    data = request.get_json()
    user_input = data.get('password')
    if user_input == ADMIN_PASSWORD:
        return jsonify({"success": True})
    else:
        return jsonify({"success": False})

@app.route('/delete/<int:id>')
def delete(id):
    conn = sqlite3.connect('water.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM water_log WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    # 🚀 Render 배포 환경 포트 연결 설정
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
