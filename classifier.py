#!/usr/bin/env python3
"""
ECCN智能分类工具 v1.0 (MVP)
输入：产品描述
输出：推荐ECCN + 置信度 + 分类依据
"""
import json
import os
import sys
import numpy as np

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eccn_db.json")

# 尝试加载sentence-transformers
USE_SEMANTIC = False  # MVP先用关键词+TF-IDF，后续升级语义匹配

class ECCNClassifier:
    def __init__(self):
        self.db = self._load_db()
        self.model = None
        self.index = None
        self.embeddings = None
        
        if USE_SEMANTIC:
            self._build_index()
    
    def _load_db(self):
        with open(DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _build_index(self):
        """构建FAISS向量索引"""
        print("🔧 加载语义模型...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # 构建文档：ECCN + description + details
        docs = []
        for entry in self.db:
            doc = f"{entry['eccn']}: {entry['description']}. {entry['details']}"
            docs.append(doc)
        
        print("🔧 构建向量索引...")
        self.embeddings = self.model.encode(docs, normalize_embeddings=True)
        
        dim = self.embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)  # 内积（余弦相似度，因为已归一化）
        self.index.add(np.array(self.embeddings).astype('float32'))
        print(f"✅ 索引构建完成: {len(docs)} 条ECCN记录")
    
    def classify(self, product_description, top_k=5):
        """分类产品"""
        if not USE_SEMANTIC:
            return self._keyword_classify(product_description, top_k)
        
        # 语义搜索
        query_emb = self.model.encode([product_description], normalize_embeddings=True)
        scores, indices = self.index.search(np.array(query_emb).astype('float32'), top_k)
        
        results = []
        for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
            entry = self.db[idx]
            confidence = max(0, min(100, score * 100))
            results.append({
                'rank': i + 1,
                'eccn': entry['eccn'],
                'description': entry['description'],
                'details': entry['details'],
                'category': entry['category'],
                'controls': entry['controls'],
                'confidence': round(confidence, 1),
            })
        
        return results
    
    def _keyword_classify(self, product_description, top_k=5):
        """关键词匹配（降级方案）"""
        desc_lower = product_description.lower()
        scored = []
        
        for entry in self.db:
            score = 0
            text = f"{entry['description']} {entry['details']}".lower()
            
            # 简单词匹配
            words = desc_lower.split()
            for w in words:
                if len(w) > 3 and w in text:
                    score += 1
            
            if score > 0:
                scored.append({
                    'rank': 0,
                    'eccn': entry['eccn'],
                    'description': entry['description'],
                    'details': entry['details'],
                    'category': entry['category'],
                    'controls': entry['controls'],
                    'confidence': min(score * 15, 80),
                })
        
        scored.sort(key=lambda x: x['confidence'], reverse=True)
        for i, s in enumerate(scored[:top_k]):
            s['rank'] = i + 1
        
        # 如果没有匹配，返回EAR99
        if not scored:
            ear99 = [e for e in self.db if e['eccn'] == 'EAR99'][0]
            return [{
                'rank': 1,
                'eccn': 'EAR99',
                'description': ear99['description'],
                'details': ear99['details'],
                'category': ear99['category'],
                'controls': ear99['controls'],
                'confidence': 50,
            }]
        
        return scored[:top_k]


def generate_html_report(query, results, output_path):
    """生成HTML分类报告"""
    top = results[0] if results else None
    
    rows_html = ""
    for r in results:
        conf = r['confidence']
        color = "#27ae60" if conf >= 70 else "#f39c12" if conf >= 40 else "#e74c3c"
        rows_html += f"""
        <tr>
            <td style="font-weight:700;font-size:16px;color:#4ecdc4">{r['eccn']}</td>
            <td>{r['description']}</td>
            <td>{r['category']}</td>
            <td>
                <div style="display:flex;align-items:center;gap:8px">
                    <div style="width:60px;height:8px;background:#2a2a4a;border-radius:4px">
                        <div style="width:{conf}%;height:8px;background:{color};border-radius:4px"></div>
                    </div>
                    <span style="font-weight:600;color:{color}">{conf}%</span>
                </div>
            </td>
            <td style="font-size:11px;color:#999">{r['controls']}</td>
        </tr>"""
    
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ECCN分类报告 - {query[:50]}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: -apple-system, 'Segoe UI', sans-serif; background:#0a0a1a; color:#e0e0e0; }}
.container {{ max-width:900px; margin:0 auto; padding:20px; }}
.header {{ background:#1a1a2e; padding:30px; border-radius:12px 12px 0 0; }}
.header h1 {{ font-size:20px; color:#fff; margin-bottom:5px; }}
.header .sub {{ color:#8892b0; font-size:13px; }}
.query-box {{ background:#12122a; padding:20px; border-bottom:1px solid #2a2a4a; }}
.query-box .label {{ color:#8892b0; font-size:12px; margin-bottom:5px; }}
.query-box .text {{ color:#fff; font-size:15px; }}
.result-box {{ background:#122d18; border-left:4px solid #27ae60; padding:20px; }}
.result-box .eccn {{ font-size:24px; font-weight:700; color:#4ecdc4; }}
.result-box .desc {{ color:#ccc; margin-top:5px; }}
.result-box .conf {{ color:#27ae60; font-size:13px; margin-top:5px; }}
.details {{ background:#1a1a2e; padding:20px; }}
.details h3 {{ font-size:14px; color:#ccc; margin-bottom:10px; }}
.details .detail-text {{ font-size:13px; color:#999; line-height:1.6; background:#12122a; padding:15px; border-radius:8px; }}
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th {{ background:#12122a; padding:12px; text-align:left; color:#8892b0; }}
td {{ padding:12px; border-bottom:1px solid #1f1f3a; }}
.other {{ background:#1a1a2e; padding:20px; }}
.other h3 {{ font-size:14px; color:#ccc; margin-bottom:15px; }}
.disclaimer {{ background:#2d2412; padding:15px; border-radius:8px; margin:20px 0; font-size:12px; color:#f39c12; }}
.footer {{ text-align:center; padding:20px; font-size:11px; color:#555; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>📋 ECCN 出口管制分类报告</h1>
        <div class="sub">Export Control Classification Number — AI-Assisted</div>
    </div>
    
    <div class="query-box">
        <div class="label">产品描述</div>
        <div class="text">{query}</div>
    </div>
    
    <div class="result-box">
        <div class="eccn">推荐分类：{top['eccn'] if top else 'N/A'}</div>
        <div class="desc">{top['description'] if top else ''}</div>
        <div class="conf">置信度：{top['confidence'] if top else 0}% | 控制理由：{top['controls'] if top else 'N/A'}</div>
    </div>
    
    <div class="details">
        <h3>📖 分类依据（CCL原文）</h3>
        <div class="detail-text">{top['details'] if top else 'N/A'}</div>
    </div>
    
    <div class="other">
        <h3>其他可能分类（Top {len(results)}）</h3>
        <table>
            <thead><tr><th>ECCN</th><th>描述</th><th>类别</th><th>置信度</th><th>控制</th></tr></thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
    
    <div class="disclaimer">
        ⚠️ <strong>免责声明</strong>：本报告由AI辅助生成，仅供初步分类参考。ECCN分类最终责任由出口商承担。
        高风险产品（军用、核相关、加密）建议咨询专业出口管制律师。
        本工具不构成法律意见，不替代BIS官方分类裁定（CCATS）。
    </div>
    
    <div class="footer">
        数据来源：U.S. Commerce Control List (CCL) — Bureau of Industry and Security (BIS)<br>
        ECCN Classification Tool v1.0 — AI-Assisted Export Control
    </div>
</div>
</body>
</html>"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return output_path


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print('  python3 classifier.py "产品描述"')
        print('示例:')
        print('  python3 classifier.py "high-speed CNC milling machine with 5-axis capability"')
        print('  python3 classifier.py "consumer laptop computer Intel i7"')
        print('  python3 classifier.py "AES-256 encryption hardware module"')
        sys.exit(1)
    
    query = sys.argv[1]
    
    print("📋 ECCN智能分类工具 v1.0")
    print("=" * 50)
    
    classifier = ECCNClassifier()
    results = classifier.classify(query)
    
    print(f"\n🔍 产品: {query}")
    print(f"\n{'='*50}")
    
    for r in results:
        marker = "⭐" if r['rank'] == 1 else "  "
        print(f"{marker} #{r['rank']} {r['eccn']} — {r['description']}")
        print(f"      置信度: {r['confidence']}% | 控制: {r['controls']}")
        print(f"      {r['details'][:100]}...")
        print()
    
    # 生成报告
    output = f"eccn_report_{query.replace(' ','_')[:30]}.html"
    generate_html_report(query, results, output)
    print(f"📄 报告已生成: {output}")


if __name__ == "__main__":
    main()
