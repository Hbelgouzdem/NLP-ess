"""Validation et parcours topologique des graphes de workflow."""

from collections import defaultdict, deque
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.contracts import ContractModel, Kind

NodeType = Literal["trigger", "classification", "condition", "review", "notification", "export", "archive", "webhook"]


class Node(ContractModel):
    """Étape du graphe et position persistée du canevas."""

    id: str = Field(min_length=1, max_length=60)
    type: NodeType
    label: str = Field("", max_length=100)
    x: float = 0
    y: float = 0
    kind: Kind | None = None
    format: Literal["json", "csv"] = "json"
    url: str | None = Field(None, max_length=500)


class Edge(ContractModel):
    """Lien orienté, activé pour l'issue choisie de l'étape source."""

    source: str
    target: str
    branch: Literal["always", "yes", "no", "approved", "rejected"] = "always"


class Graph(ContractModel):
    """DAG exécutable avec un point d'entrée unique."""

    nodes: list[Node] = Field(min_length=1, max_length=40)
    edges: list[Edge] = Field(max_length=100)

    @model_validator(mode="after")
    def validate_graph(self):
        """Vérifie les branchements, la configuration et la connexité."""
        nodes = {node.id: node for node in self.nodes}
        trigger = [node.id for node in self.nodes if node.type == "trigger"]
        if len(nodes) != len(self.nodes) or len(trigger) != 1:
            raise ValueError("Un seul déclencheur et des identifiants distincts sont requis")
        seen = set()
        for node in self.nodes:
            if node.type == "condition" and node.kind is None:
                raise ValueError("Une condition doit préciser un type")
            if node.type == "webhook":
                from app.workflows.integrations import check_url

                check_url(node.url or "", resolve=False)
        for edge in self.edges:
            item = (edge.source, edge.target, edge.branch)
            if edge.source not in nodes or edge.target not in nodes or edge.target == trigger[0] or item in seen:
                raise ValueError("Lien invalide ou en double")
            allowed = {"condition": {"yes", "no"}, "review": {"approved", "rejected"}}.get(
                nodes[edge.source].type, set()
            )
            if edge.branch != "always" and edge.branch not in allowed:
                raise ValueError("Branchement incompatible avec l'étape source")
            seen.add(item)
        order, parents = traversal(self)
        if len(order) != len(nodes):
            raise ValueError("Le graphe contient un cycle")
        if any(node != trigger[0] and not parents[node] for node in nodes):
            raise ValueError("Chaque étape doit être reliée au déclencheur")
        return self


class WorkflowInput(ContractModel):
    """Nom, état et graphe d'une nouvelle version."""

    name: str = Field(min_length=1, max_length=100)
    enabled: bool = False
    graph: Graph
    version: int | None = None


def traversal(graph):
    """Retourne l'ordre topologique et les liens entrants."""
    children, parents = defaultdict(list), defaultdict(list)
    indegree = {node.id: 0 for node in graph.nodes}
    for edge in graph.edges:
        children[edge.source].append(edge.target)
        parents[edge.target].append(edge)
        indegree[edge.target] += 1
    queue = deque(key for key, count in indegree.items() if not count)
    order = []
    while queue:
        key = queue.popleft()
        order.append(key)
        for child in children[key]:
            indegree[child] -= 1
            if not indegree[child]:
                queue.append(child)
    return order, parents
