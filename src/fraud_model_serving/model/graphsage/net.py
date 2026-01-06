"""GraphSAGE network definition."""

import torch
import torch.nn as nn
from torch_geometric.nn import SAGEConv


class GraphSAGE(nn.Module):
    """GraphSAGE model for fraud detection."""

    def __init__(
        self,
        in_channels: int,
        hidden_channels: int,
        out_channels: int,
        num_layers: int = 2,
        dropout: float = 0.5,
    ) -> None:
        """Initialize GraphSAGE model.

        Args:
            in_channels: Input feature dimension
            hidden_channels: Hidden layer dimension
            out_channels: Output embedding dimension
            num_layers: Number of GraphSAGE layers
            dropout: Dropout probability
        """
        super().__init__()

        self.num_layers = num_layers
        self.dropout = dropout

        # GraphSAGE layers
        self.convs = nn.ModuleList()
        self.convs.append(SAGEConv(in_channels, hidden_channels))
        for _ in range(num_layers - 2):
            self.convs.append(SAGEConv(hidden_channels, hidden_channels))
        self.convs.append(SAGEConv(hidden_channels, out_channels))

        # Batch normalization
        self.batch_norms = nn.ModuleList()
        for _ in range(num_layers - 1):
            self.batch_norms.append(nn.BatchNorm1d(hidden_channels))

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> torch.Tensor:
        """Forward pass.

        Args:
            x: Node features of shape (num_nodes, in_channels)
            edge_index: Edge connectivity of shape (2, num_edges)

        Returns:
            Node embeddings of shape (num_nodes, out_channels)
        """
        for i, conv in enumerate(self.convs[:-1]):
            x = conv(x, edge_index)
            x = self.batch_norms[i](x)
            x = torch.relu(x)
            x = torch.dropout(x, p=self.dropout, train=self.training)

        # Final layer without batch norm and activation
        x = self.convs[-1](x, edge_index)

        return x


class FraudDetectionModel(nn.Module):
    """Complete fraud detection model with GraphSAGE + MLP."""

    def __init__(
        self,
        in_channels: int,
        hidden_channels: int,
        out_channels: int,
        mlp_hidden_dim: int,
        num_layers: int = 2,
        dropout: float = 0.5,
    ) -> None:
        """Initialize fraud detection model.

        Args:
            in_channels: Input feature dimension
            hidden_channels: GraphSAGE hidden channels
            out_channels: GraphSAGE output channels
            mlp_hidden_dim: MLP hidden layer dimension
            num_layers: Number of GraphSAGE layers
            dropout: Dropout probability
        """
        super().__init__()

        self.graphsage = GraphSAGE(
            in_channels=in_channels,
            hidden_channels=hidden_channels,
            out_channels=out_channels,
            num_layers=num_layers,
            dropout=dropout,
        )

        # MLP head for binary classification
        self.mlp = nn.Sequential(
            nn.Linear(out_channels, mlp_hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(mlp_hidden_dim, 1),
            nn.Sigmoid(),
        )

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        node_idx: int | None = None,
    ) -> torch.Tensor:
        """Forward pass to get fraud probability for target node.

        Args:
            x: Node features of shape (num_nodes, in_channels)
            edge_index: Edge connectivity of shape (2, num_edges)
            node_idx: Index of target node (if None, return all nodes)

        Returns:
            Fraud probability (or probabilities if node_idx is None)
        """
        # Get node embeddings
        embeddings = self.graphsage(x, edge_index)

        # Get prediction for target node or all nodes
        if node_idx is not None:
            node_embedding = embeddings[node_idx].unsqueeze(0)
            score = self.mlp(node_embedding)
        else:
            score = self.mlp(embeddings)

        return score

    def get_embeddings(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> torch.Tensor:
        """Get node embeddings without classification.

        Args:
            x: Node features of shape (num_nodes, in_channels)
            edge_index: Edge connectivity of shape (2, num_edges)

        Returns:
            Node embeddings of shape (num_nodes, out_channels)
        """
        return self.graphsage(x, edge_index)
