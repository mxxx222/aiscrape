"""
Database storage for cybersecurity findings
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
import logging

try:
    from .cybersecurity_scraper import SecurityAdvisory, ThreatIntel
except ImportError:
    # Handle case when imported from examples directory
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from cybersecurity_scraper import SecurityAdvisory, ThreatIntel

logger = logging.getLogger(__name__)


class CyberSecurityDB:
    """SQLite database for storing cybersecurity findings"""
    
    def __init__(self, db_path: str = "cybersecurity.db"):
        self.db_path = Path(db_path)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Vulnerabilities table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vulnerabilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cve_id TEXT UNIQUE,
                title TEXT NOT NULL,
                description TEXT,
                severity TEXT,
                cvss_score REAL,
                affected_products TEXT,
                published_date TEXT,
                mitigation TEXT,
                reference_links TEXT,
                keywords TEXT,
                confidence REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Threat intelligence table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS threat_intel (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ioc_type TEXT NOT NULL,
                ioc_value TEXT UNIQUE,
                threat_actor TEXT,
                campaign TEXT,
                first_seen TEXT,
                last_seen TEXT,
                confidence REAL,
                context TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Research sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS research_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keywords TEXT NOT NULL,
                findings_count INTEGER,
                generated_at TEXT,
                session_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_advisory(self, advisory: SecurityAdvisory) -> bool:
        """Save security advisory to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO vulnerabilities 
                (cve_id, title, description, severity, affected_products, published_date, 
                 mitigation, reference_links, keywords, confidence)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                advisory.cve_id,
                advisory.title,
                advisory.description,
                advisory.severity,
                json.dumps(advisory.affected_products),
                advisory.published_date,
                advisory.mitigation,
                json.dumps(advisory.references),
                json.dumps(advisory.keywords),
                advisory.confidence
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Failed to save advisory: {e}")
            return False
    
    def save_threat_intel(self, threat: ThreatIntel) -> bool:
        """Save threat intelligence to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO threat_intel 
                (ioc_type, ioc_value, threat_actor, campaign, first_seen, last_seen, confidence, context)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                threat.ioc_type,
                threat.ioc_value,
                threat.threat_actor,
                threat.campaign,
                threat.first_seen,
                threat.last_seen,
                threat.confidence,
                json.dumps(threat.dict())
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Failed to save threat intel: {e}")
            return False
    
    def save_research_session(self, keywords: List[str], knowledge_base: Dict[str, Any]) -> bool:
        """Save research session results"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            findings_count = (
                len(knowledge_base.get("vulnerabilities", [])) +
                len(knowledge_base.get("threat_intel", [])) +
                len(knowledge_base.get("advisories", []))
            )
            
            cursor.execute('''
                INSERT INTO research_sessions 
                (keywords, findings_count, generated_at, session_data)
                VALUES (?, ?, ?, ?)
            ''', (
                json.dumps(keywords),
                findings_count,
                knowledge_base.get("generated_at", datetime.now().isoformat()),
                json.dumps(knowledge_base)
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Failed to save research session: {e}")
            return False
    
    def get_vulnerabilities_by_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        """Get vulnerabilities containing specific keyword"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM vulnerabilities 
            WHERE keywords LIKE ? OR title LIKE ? OR description LIKE ?
            ORDER BY published_date DESC
        ''', (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert sqlite3.Row objects to dictionaries
        result = []
        for row in rows:
            result.append({
                'id': row[0],
                'cve_id': row[1],
                'title': row[2],
                'description': row[3],
                'severity': row[4],
                'cvss_score': row[5],
                'affected_products': row[6],
                'published_date': row[7],
                'mitigation': row[8],
                'reference_links': row[9],
                'keywords': row[10],
                'confidence': row[11],
                'created_at': row[12],
                'updated_at': row[13]
            })
        
        return result
    
    def get_recent_research_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent research sessions"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM research_sessions 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert sqlite3.Row objects to dictionaries
        result = []
        for row in rows:
            result.append({
                'id': row[0],
                'keywords': row[1],
                'findings_count': row[2],
                'generated_at': row[3],
                'session_data': row[4],
                'created_at': row[5]
            })
        
        return result