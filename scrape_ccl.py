#!/usr/bin/env python3
"""
从BIS EAR Part 774 Supplement 1 (CCL) 抓取ECCN数据
使用eCFR API获取结构化数据
"""
import json
import re
import urllib.request

def fetch_ecfr_ccl():
    """从eCFR API获取EAR Part 774的CCL数据"""
    # eCFR API - Title 15, Subtitle B, Chapter VII, Subchapter C, Part 774
    url = "https://www.ecfr.gov/api/versioner/v1/full/current/title-15.json?part=774"
    print("📥 正在从eCFR获取CCL数据...")
    
    req = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        return data
    except Exception as e:
        print(f"❌ eCFR API失败: {e}")
        return None

def parse_eccn_from_text(text):
    """从文本中提取ECCN条目"""
    # ECCN格式: 数字+字母+数字+数字+数字 (如 3A001, 5D002)
    pattern = r'\b([0-9][A-E]\d{3})\b'
    return re.findall(pattern, text)

def build_eccn_database_from_supplement():
    """构建ECCN数据库 - 使用BIS网站的CCL数据"""
    # 直接用已知的ECCN条目结构构建
    # Category 0-9, Group A-E
    categories = {
        0: "Nuclear Materials, Facilities and Equipment",
        1: "Special Materials and Related Equipment", 
        2: "Materials Processing",
        3: "Electronics",
        4: "Computers",
        5: "Telecommunications and Information Security",
        6: "Sensors and Lasers",
        7: "Navigation and Avionics",
        8: "Marine",
        9: "Aerospace and Propulsion"
    }
    
    groups = {
        'A': "Systems, Equipment, and Components",
        'B': "Test, Inspection, and Production Equipment",
        'C': "Materials",
        'D': "Software",
        'E': "Technology"
    }
    
    return categories, groups

def fetch_eccn_descriptions():
    """从BIS网站获取ECCN描述"""
    # 使用BIS Commerce Control List的公开数据
    url = "https://www.bis.doc.gov/index.php/documents/regulations-docs/2714-supplement-no-1-to-part-774-commerce-control-list-2/file"
    
    print("📥 尝试从BIS下载CCL PDF...")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status == 200:
                with open('ccl_supplement.pdf', 'wb') as f:
                    f.write(resp.read())
                print("✅ CCL PDF下载成功")
                return True
    except Exception as e:
        print(f"⚠️ PDF下载失败: {e}")
    return False

def build_core_eccn_db():
    """构建核心ECCN数据库（基于最常用的ECCN条目）"""
    # 这是外贸中最常遇到的ECCN条目
    eccn_db = [
        # Category 3 - Electronics
        {"eccn": "3A001", "description": "Electronic components and circuits", "details": "Heterostructure semiconductor devices, MMICs, superconducting components, high-temperature superconducting devices", "category": "Electronics", "controls": "NS, AT"},
        {"eccn": "3A002", "description": "General purpose electronic equipment", "details": "Recording equipment with bandwidth exceeding 4 MHz per channel, signal analyzers exceeding 31.8 GHz, frequency synthesizers", "category": "Electronics", "controls": "NS, AT"},
        {"eccn": "3A003", "description": "Wire or cable connectors and assemblies", "details": "Connectors for underwater use, fiber optic connectors for single-mode operation", "category": "Electronics", "controls": "NS, AT"},
        {"eccn": "3A991", "description": "Electronic devices and components not controlled by 3A001", "details": "General purpose integrated circuits, discrete components, displays", "category": "Electronics", "controls": "AT"},
        {"eccn": "3A992", "description": "General purpose electronic equipment not controlled by 3A002", "details": "Signal generators, network analyzers with lower specifications", "category": "Electronics", "controls": "AT"},
        
        # Category 4 - Computers  
        {"eccn": "4A003", "description": "Digital computers, electronic assemblies, and related equipment", "details": "Computers with adjusted peak performance exceeding thresholds, systolic array computers", "category": "Computers", "controls": "NS, AT"},
        {"eccn": "4A004", "description": "Computers with enhanced performance features", "details": "Specifically designed for aggregating computing performance", "category": "Computers", "controls": "NS, AT"},
        {"eccn": "4A994", "description": "Computers not controlled by 4A003 or 4A004", "details": "General purpose computers and electronic assemblies below controlled thresholds", "category": "Computers", "controls": "AT"},
        {"eccn": "4D001", "description": "Software specially designed for development/production of equipment in 4A or 4B", "details": "Development software for controlled computers", "category": "Computers", "controls": "NS, AT"},
        {"eccn": "4D994", "description": "Software not controlled by 4D001", "details": "Mass market software, general operating systems", "category": "Computers", "controls": "AT"},
        
        # Category 5 Part 1 - Telecommunications
        {"eccn": "5A001", "description": "Telecommunications systems and equipment", "details": "Underwater communications, radio equipment with spread spectrum, network communications exceeding thresholds", "category": "Telecommunications", "controls": "NS, AT"},
        {"eccn": "5A002", "description": "Information security systems and equipment", "details": "Cryptographic systems, cryptanalytic equipment, network surveillance systems", "category": "Telecommunications", "controls": "NS, AT, EI"},
        {"eccn": "5A991", "description": "Telecommunication equipment not controlled by 5A001", "details": "General radio equipment, switches, routers", "category": "Telecommunications", "controls": "AT"},
        {"eccn": "5A992", "description": "Equipment not controlled by 5A002", "details": "Encryption items with limited cryptographic functionality", "category": "Telecommunications", "controls": "AT"},
        {"eccn": "5D002", "description": "Information security software", "details": "Software for cryptographic functionality, cryptanalytic functions", "category": "Telecommunications", "controls": "NS, AT, EI"},
        
        # Category 1 - Special Materials
        {"eccn": "1A002", "description": "Composite structures or laminates", "details": "Made from organic matrix, metallic matrix, or ceramic matrix composites", "category": "Special Materials", "controls": "NS, AT"},
        {"eccn": "1A004", "description": "Protective and detection equipment", "details": "Chemical/biological detection, protective masks, decontamination equipment", "category": "Special Materials", "controls": "NS, CB, AT"},
        {"eccn": "1C350", "description": "Chemicals that may be used as precursors for toxic chemical agents", "details": "Thiodiglycol, phosphorus trichloride, and other scheduled chemicals", "category": "Special Materials", "controls": "CB, AT"},
        {"eccn": "1C351", "description": "Human pathogens, zoonoses, and toxins", "details": "Viruses, bacteria, and toxins controlled under biological weapons conventions", "category": "Special Materials", "controls": "CB, AT"},
        
        # Category 2 - Materials Processing
        {"eccn": "2A001", "description": "Anti-friction bearings, bearing systems, and components", "details": "Ball bearings, roller bearings with tolerances specified by ABEC or ISO standards", "category": "Materials Processing", "controls": "NS, AT"},
        {"eccn": "2B001", "description": "Machine tools for cutting metals, ceramics or composites", "details": "CNC turning, milling, grinding machines with positioning accuracy thresholds", "category": "Materials Processing", "controls": "NS, AT"},
        {"eccn": "2B350", "description": "Chemical manufacturing facilities and equipment", "details": "Reaction vessels, storage tanks, heat exchangers for chemical weapons precursors", "category": "Materials Processing", "controls": "CB, AT"},
        
        # Category 6 - Sensors and Lasers
        {"eccn": "6A001", "description": "Acoustics systems and equipment", "details": "Marine acoustic systems, sonar, acoustic projectors", "category": "Sensors and Lasers", "controls": "NS, AT"},
        {"eccn": "6A002", "description": "Optical sensors and equipment", "details": "Image intensifier tubes, focal plane arrays, infrared cameras", "category": "Sensors and Lasers", "controls": "NS, AT"},
        {"eccn": "6A003", "description": "Cameras and camera systems", "details": "Instrumentation cameras, high-speed cameras exceeding thresholds", "category": "Sensors and Lasers", "controls": "NS, AT"},
        {"eccn": "6A005", "description": "Lasers and laser components", "details": "Gas lasers, semiconductor lasers, solid state lasers exceeding power thresholds", "category": "Sensors and Lasers", "controls": "NS, AT"},
        {"eccn": "6A006", "description": "Magnetometers and magnetic gradiometers", "details": "Using optically pumped or nuclear precession technology", "category": "Sensors and Lasers", "controls": "NS, AT"},
        
        # Category 7 - Navigation
        {"eccn": "7A003", "description": "Inertial navigation systems and components", "details": "INS, gyroscopes, accelerometers exceeding accuracy thresholds", "category": "Navigation", "controls": "NS, MT, AT"},
        {"eccn": "7A103", "description": "Instrumentation and navigation for rockets/missiles", "details": "Integrated flight instrument systems, GPS receivers for rockets", "category": "Navigation", "controls": "MT, AT"},
        
        # Category 9 - Aerospace
        {"eccn": "9A004", "description": "Space launch vehicles and spacecraft", "details": "Launch vehicles, spacecraft buses, spacecraft payloads", "category": "Aerospace", "controls": "NS, MT, AT"},
        {"eccn": "9A012", "description": "Unmanned aerial vehicles (UAVs)", "details": "UAVs with range exceeding 300km or endurance exceeding 30 min at 46.3 km altitude", "category": "Aerospace", "controls": "NS, MT, AT"},
        {"eccn": "9A515", "description": "Spacecraft and related commodities", "details": "Spacecraft, satellite buses, space-qualified components (600 series)", "category": "Aerospace", "controls": "NS, RS, AT"},
        
        # EAR99 catch-all
        {"eccn": "EAR99", "description": "Items subject to EAR but not listed on CCL", "details": "Commercial items not specifically controlled. Most consumer goods, food, tools, general industrial equipment fall here. No license required for most destinations.", "category": "General", "controls": "None (basic EAR restrictions apply)"},
    ]
    return eccn_db

if __name__ == "__main__":
    db = build_core_eccn_db()
    with open('eccn_db.json', 'w', encoding='utf-8') as f:
        json.dump(db, f, indent=2, ensure_ascii=False)
    print(f"✅ ECCN数据库构建完成: {len(db)} 条目")
    
    # 也尝试下载完整CCL
    fetch_eccn_descriptions()
