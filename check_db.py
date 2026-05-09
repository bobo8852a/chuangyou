import sqlite3
import json

conn = sqlite3.connect('data/geo_api.db')
cursor = conn.cursor()

print('=== 最近的审核记录 ===')
cursor.execute('SELECT id, title, platform, total_score, grade, passed, result_data FROM audit_records ORDER BY created_at DESC LIMIT 5')
for row in cursor.fetchall():
    print(f'ID: {row[0][:8]}...')
    print(f'  标题: {row[1][:50] if row[1] else "N/A"}')
    print(f'  平台: {row[2]}, 得分: {row[3]}, 等级: {row[4]}, 通过: {row[5]}')
    if row[6]:
        try:
            result_data = json.loads(row[6])
            if result_data.get('type') == 'rewrite':
                print(f'  类型: 改写记录')
                print(f'  原标题: {result_data.get("original_title", "")[:50]}')
                print(f'  改写后标题: {result_data.get("rewritten_title", "")[:50]}')
                print(f'  改写后正文长度: {len(result_data.get("rewritten_body", ""))}')
                print(f'  changes 数量: {len(result_data.get("changes", []))}')
        except:
            pass
    print()

print('=== LLM 调用日志 ===')
cursor.execute('SELECT id, model, purpose, response_snippet FROM llm_call_logs ORDER BY created_at DESC LIMIT 5')
for row in cursor.fetchall():
    print(f'ID: {row[0][:8]}...')
    print(f'  模型: {row[1]}, 目的: {row[2]}')
    snippet = row[3] if row[3] else ''
    print(f'  响应摘要: {snippet[:300]}')
    print()

conn.close()
