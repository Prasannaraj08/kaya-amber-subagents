"""Unified FastMCP Server for Kaya AI Amber Sub-Agents.

Exposes all 3 specialist vertical procurement agents through ONE MCP server:
1. check_spec_compliance
2. level_bids
3. assess_delivery_risk

Every tool returns a validated Pydantic v2 AgentResponseEnvelope JSON dict.
"""

try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP  # type: ignore[no-redef]

from src.agents.bid_leveling.agent import BidLevelingAgent
from src.agents.delivery_risk.agent import DeliveryRiskAgent
from src.agents.spec_compliance.agent import SpecComplianceAgent

mcp = FastMCP("kaya-amber-procurement-suite")


@mcp.tool()
def check_spec_compliance(spec_path: str, submittal_path: str) -> dict:
    """Check supplier equipment submittal against project specification clause-by-clause.

    Args:
        spec_path: Path to project specification file (.txt or .pdf).
        submittal_path: Path to supplier submittal file (.txt or .pdf).

    Returns:
        Validated AgentResponseEnvelope dictionary.
    """
    agent = SpecComplianceAgent()
    envelope = agent.verify(spec_path=spec_path, submittal_path=submittal_path)
    return envelope.model_dump(mode="json")


@mcp.tool()
def level_bids(scope_path: str, bid_paths: list[str]) -> dict:
    """Normalize competing subcontractor bids to a common scope and flag hidden exclusions.

    Args:
        scope_path: Path to master scope of work file (.txt or .pdf).
        bid_paths: List of paths to competing bid files (.csv, .xlsx, .txt, .pdf).

    Returns:
        Validated AgentResponseEnvelope dictionary.
    """
    agent = BidLevelingAgent()
    envelope = agent.level_bids(scope_path=scope_path, bid_paths=bid_paths)
    return envelope.model_dump(mode="json")


@mcp.tool()
def assess_delivery_risk(schedule_path: str, po_path: str) -> dict:
    """Assess purchase orders against master schedule and forecast P10/P50/P90 delay ranges.

    Args:
        schedule_path: Path to master project schedule CSV file.
        po_path: Path to purchase order log CSV file.

    Returns:
        Validated AgentResponseEnvelope dictionary.
    """
    agent = DeliveryRiskAgent()
    envelope = agent.assess_risk(schedule_path=schedule_path, po_path=po_path)
    return envelope.model_dump(mode="json")


if __name__ == "__main__":
    mcp.run()
