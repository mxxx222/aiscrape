"""
Knowledge Graph Builder using DeepSeek R1
Sequential crawling and entity relationship extraction
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Set
from urllib.parse import urlparse, urljoin
import json
import hashlib

try:
    import networkx as nx
except ImportError:
    nx = None

from .base_scraper import BaseScraper
from .models import ScrapingResult

logger = logging.getLogger(__name__)


class KnowledgeGraphBuilder(BaseScraper):
    """
    Advanced knowledge graph builder using DeepSeek R1 for intelligent crawling
    and relationship extraction. Builds comprehensive knowledge bases from web data.
    """

    def __init__(
        self,
        name: str = "knowledge_graph_builder",
        model_path: str = "/models/deepseek-r1-8b",
        max_depth: int = 3,
        max_nodes: int = 1000,
        **kwargs
    ):
        super().__init__(name)
        self.model_path = model_path
        self.max_depth = max_depth
        self.max_nodes = max_nodes

        self.graph = None
        self.visited_urls = set()
        self.entity_cache = {}

        self._check_dependencies()

    def _check_dependencies(self):
        """Check if required dependencies are available"""
        if nx is None:
            raise ImportError(
                "NetworkX is required for KnowledgeGraphBuilder. "
                "Install with: pip install networkx"
            )

    def _initialize_graph(self):
        """Initialize the knowledge graph"""
        if self.graph is None:
            self.graph = nx.DiGraph()
            # Add metadata
            self.graph.graph['created_by'] = 'AI Scraper Stack'
            self.graph.graph['model'] = 'DeepSeek R1'

    async def _extract_entities_and_relations(
        self,
        content: str,
        source_url: str
    ) -> Dict[str, Any]:
        """
        Use DeepSeek R1 to extract entities and relationships from content

        Args:
            content: Text content to analyze
            source_url: Source URL for context

        Returns:
            Dictionary containing entities and relationships
        """
        # This is a placeholder for DeepSeek R1 integration
        # In production, this would call the DeepSeek model

        prompt = f"""
        Analyze the following content from {source_url} and extract:

        1. Named entities (people, organizations, locations, products, etc.)
        2. Relationships between entities
        3. Key facts and attributes
        4. Topics and categories

        Content:
        {content[:2000]}...  # Truncated for token limits

        Return as JSON:
        {{
            "entities": [
                {{"type": "person", "name": "Entity Name", "attributes": {{"key": "value"}}}}
            ],
            "relationships": [
                {{"source": "Entity A", "target": "Entity B", "type": "relationship_type", "properties": {{"key": "value"}}}}
            ],
            "topics": ["topic1", "topic2"],
            "facts": ["fact1", "fact2"]
        }}
        """

        # Placeholder response - in production, this would call DeepSeek R1
        return {
            "entities": [],
            "relationships": [],
            "topics": [],
            "facts": []
        }

    def _add_entity_to_graph(self, entity: Dict[str, Any]):
        """
        Add an entity node to the knowledge graph

        Args:
            entity: Entity dictionary with type, name, and attributes
        """
        node_id = f"{entity['type']}:{entity['name']}"
        self.graph.add_node(
            node_id,
            **entity,
            node_type='entity'
        )

    def _add_relationship_to_graph(self, relationship: Dict[str, Any]):
        """
        Add a relationship edge to the knowledge graph

        Args:
            relationship: Relationship dictionary
        """
        source_id = f"{relationship.get('source_type', 'unknown')}:{relationship['source']}"
        target_id = f"{relationship.get('target_type', 'unknown')}:{relationship['target']}"

        self.graph.add_edge(
            source_id,
            target_id,
            **relationship,
            edge_type='relationship'
        )

    async def _crawl_url(
        self,
        url: str,
        depth: int = 0,
        parent_url: Optional[str] = None
    ):
        """
        Crawl a single URL and extract knowledge

        Args:
            url: URL to crawl
            depth: Current crawling depth
            parent_url: Parent URL for relationship tracking
        """
        if url in self.visited_urls or len(self.graph.nodes) >= self.max_nodes:
            return

        if depth > self.max_depth:
            return

        self.visited_urls.add(url)

        try:
            # Fetch content
            html_content = await self._fetch_html(url)

            # Clean and extract text
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')

            # Remove scripts and styles
            for script in soup(["script", "style"]):
                script.decompose()

            text_content = soup.get_text(separator=' ', strip=True)

            # Extract entities and relationships
            extracted_data = await self._extract_entities_and_relations(text_content, url)

            # Add URL node
            url_node_id = f"url:{url}"
            self.graph.add_node(
                url_node_id,
                type='url',
                url=url,
                depth=depth,
                content_length=len(text_content),
                node_type='source'
            )

            # Connect to parent URL
            if parent_url:
                parent_node_id = f"url:{parent_url}"
                self.graph.add_edge(
                    parent_node_id,
                    url_node_id,
                    type='links_to',
                    edge_type='navigation'
                )

            # Add entities
            for entity in extracted_data.get('entities', []):
                self._add_entity_to_graph(entity)

                # Connect entity to source URL
                entity_id = f"{entity['type']}:{entity['name']}"
                self.graph.add_edge(
                    url_node_id,
                    entity_id,
                    type='mentions',
                    confidence=entity.get('confidence', 0.8),
                    edge_type='extraction'
                )

            # Add relationships
            for relationship in extracted_data.get('relationships', []):
                self._add_relationship_to_graph(relationship)

            # Extract and queue new URLs for crawling
            if depth < self.max_depth:
                new_urls = self._extract_links(soup, url)
                for new_url in new_urls[:5]:  # Limit to 5 links per page
                    if new_url not in self.visited_urls:
                        await self._crawl_url(new_url, depth + 1, url)

        except Exception as e:
            logger.error(f"Failed to crawl {url}: {e}")

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """
        Extract links from HTML content

        Args:
            soup: BeautifulSoup object
            base_url: Base URL for resolving relative links

        Returns:
            List of absolute URLs
        """
        links = []
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            absolute_url = urljoin(base_url, href)

            # Filter to same domain and valid URLs
            if self._is_valid_crawl_url(absolute_url, base_url):
                links.append(absolute_url)

        return list(set(links))  # Remove duplicates

    def _is_valid_crawl_url(self, url: str, base_url: str) -> bool:
        """
        Check if URL is valid for crawling

        Args:
            url: URL to check
            base_url: Base URL for domain comparison

        Returns:
            True if URL should be crawled
        """
        try:
            parsed_url = urlparse(url)
            parsed_base = urlparse(base_url)

            # Same domain
            if parsed_url.netloc != parsed_base.netloc:
                return False

            # Not a fragment or anchor link
            if parsed_url.fragment and not parsed_url.path:
                return False

            # Supported schemes
            if parsed_url.scheme not in ['http', 'https']:
                return False

            # Skip common non-content URLs
            skip_patterns = ['/search', '/login', '/signup', '/admin', '/api/']
            if any(pattern in parsed_url.path.lower() for pattern in skip_patterns):
                return False

            return True

        except Exception:
            return False

    async def build_graph(
        self,
        seed_urls: List[str],
        entity_types: Optional[List[str]] = None,
        **kwargs
    ) -> ScrapingResult:
        """
        Build knowledge graph from seed URLs

        Args:
            seed_urls: Initial URLs to start crawling from
            entity_types: Types of entities to focus on
            **kwargs: Additional arguments

        Returns:
            ScrapingResult with graph data
        """
        start_time = asyncio.get_event_loop().time()

        try:
            self._initialize_graph()

            # Crawl from seed URLs
            for seed_url in seed_urls:
                await self._crawl_url(seed_url, depth=0)

            duration = asyncio.get_event_loop().time() - start_time

            graph_data = {
                "nodes": list(self.graph.nodes(data=True)),
                "edges": list(self.graph.edges(data=True)),
                "metadata": {
                    "total_nodes": len(self.graph.nodes),
                    "total_edges": len(self.graph.edges),
                    "max_depth": self.max_depth,
                    "seed_urls": seed_urls,
                    "entity_types": entity_types or []
                }
            }

            return self._create_result(
                success=True,
                url=",".join(seed_urls),
                duration=duration,
                data=graph_data,
                metadata={
                    "graph_builder": "deepseek_r1",
                    "model_path": self.model_path,
                    "crawling_stats": {
                        "urls_visited": len(self.visited_urls),
                        "nodes_created": len(self.graph.nodes),
                        "edges_created": len(self.graph.edges)
                    }
                }
            )

        except Exception as e:
            duration = asyncio.get_event_loop().time() - start_time
            logger.error(f"Knowledge graph building failed: {e}")

            return self._create_result(
                success=False,
                url=",".join(seed_urls),
                duration=duration,
                error_message=str(e),
                metadata={"error_type": type(e).__name__}
            )

    def export_neo4j(self, uri: str = "bolt://localhost:7687", **kwargs):
        """
        Export knowledge graph to Neo4j database

        Args:
            uri: Neo4j connection URI
            **kwargs: Additional Neo4j connection parameters
        """
        try:
            from neo4j import GraphDatabase

            driver = GraphDatabase.driver(uri, **kwargs)

            with driver.session() as session:
                # Clear existing data
                session.run("MATCH (n) DETACH DELETE n")

                # Create nodes
                for node_id, node_data in self.graph.nodes(data=True):
                    labels = [node_data.get('type', 'Node'), 'ScrapedData']
                    properties = {k: v for k, v in node_data.items() if k != 'type'}

                    query = f"CREATE (n:{':'.join(labels)} $props)"
                    session.run(query, props=properties)

                # Create relationships
                for source, target, edge_data in self.graph.edges(data=True):
                    rel_type = edge_data.get('type', 'RELATED_TO').upper().replace(' ', '_')
                    properties = {k: v for k, v in edge_data.items() if k != 'type'}

                    query = f"""
                    MATCH (a {{id: $source_id}}), (b {{id: $target_id}})
                    CREATE (a)-[r:{rel_type} $props]->(b)
                    """
                    session.run(query, source_id=source, target_id=target, props=properties)

            logger.info(f"Successfully exported graph to Neo4j: {len(self.graph.nodes)} nodes, {len(self.graph.edges)} edges")

        except ImportError:
            logger.error("Neo4j driver not installed. Install with: pip install neo4j")
        except Exception as e:
            logger.error(f"Failed to export to Neo4j: {e}")

    def export_json(self, filepath: str):
        """
        Export knowledge graph to JSON file

        Args:
            filepath: Path to save JSON file
        """
        try:
            graph_data = {
                "nodes": [{"id": node_id, **node_data} for node_id, node_data in self.graph.nodes(data=True)],
                "edges": [{"source": source, "target": target, **edge_data} for source, target, edge_data in self.graph.edges(data=True)],
                "metadata": dict(self.graph.graph)
            }

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(graph_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Successfully exported graph to JSON: {filepath}")

        except Exception as e:
            logger.error(f"Failed to export to JSON: {e}")

    def get_graph_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the knowledge graph

        Returns:
            Dictionary with graph statistics
        """
        if self.graph is None:
            return {"error": "Graph not initialized"}

        node_types = {}
        edge_types = {}

        for node_id, node_data in self.graph.nodes(data=True):
            node_type = node_data.get('type', 'unknown')
            node_types[node_type] = node_types.get(node_type, 0) + 1

        for source, target, edge_data in self.graph.edges(data=True):
            edge_type = edge_data.get('type', 'unknown')
            edge_types[edge_type] = edge_types.get(edge_type, 0) + 1

        return {
            "total_nodes": len(self.graph.nodes),
            "total_edges": len(self.graph.edges),
            "node_types": node_types,
            "edge_types": edge_types,
            "density": nx.density(self.graph) if len(self.graph.nodes) > 1 else 0,
            "average_degree": sum(dict(self.graph.degree()).values()) / len(self.graph.nodes) if self.graph.nodes else 0
        }