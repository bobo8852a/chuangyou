import sqlite3
import json

conn = sqlite3.connect('data/geo_api.db')
cursor = conn.cursor()

print('=== 检查审核记录的错误项 ===')
cursor.execute('''
    SELECT id, title, total_score, dso_score, seo_score, geo_score, grade, passed 
    FROM audit_records 
    WHERE result_data NOT LIKE '%"type": "rewrite"%' OR result_data IS NULL
    ORDER BY created_at DESC LIMIT 5
''')
for row in cursor.fetchall():
    record_id = row[0]
    title = row[1] or "N/A"
    total_score = row[2]
    dso_score = row[3]
    seo_score = row[4]
    geo_score = row[5]
    grade = row[6]
    passed = row[7]
    
    print(f'ID: {record_id[:8]}...')
    print(f'  标题: {title[:40]}')
    print(f'  得分: total={total_score}, dso={dso_score}, seo={seo_score}, geo={geo_score}')
    print(f'  等级: {grade}, 通过: {passed}')
    print()

print('=== SEO 得分为什么只有 8.79？===')
print('这说明 SEO 规则检查中有 error 级别的规则未通过')
print()

conn.close()
