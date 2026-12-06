"""
AgroClima Café

Persistência das decisões coordenadas da camada de Inteligência.

Versão..........: 1.0
MP..............: MP-01.4.7
"""

import uuid

from django.db import models


class CoordinatedDecision(models.Model):
    """
    Registro imutável da decisão coordenada produzida pelo
    InterpretationCoordinator.

    A tabela preserva a evidência necessária para reconstrução da execução
    sem recalcular regras ou sobrescrever resultados históricos.
    """

    coordination_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name="ID da coordenação",
    )

    coordinator_version = models.CharField(
        max_length=32,
        verbose_name="Versão do Coordinator",
    )

    policy_version = models.CharField(
        max_length=32,
        verbose_name="Versão da política",
    )

    municipio_id = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        verbose_name="ID do município",
    )

    municipio_nome = models.CharField(
        max_length=150,
        null=True,
        blank=True,
        verbose_name="Município",
    )

    analysis_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Data/hora da análise",
    )

    reference_time = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Data/hora de referência",
    )

    rule_results = models.JSONField(
        default=list,
        verbose_name="Resultados das regras",
    )

    coordinated_results = models.JSONField(
        default=list,
        verbose_name="Resultados coordenados",
    )

    explainability = models.JSONField(
        default=dict,
        verbose_name="Explicabilidade",
    )

    context_snapshot = models.JSONField(
        default=dict,
        verbose_name="Contexto da execução",
    )

    coordination_status = models.CharField(
        max_length=40,
        default="coordinated",
        verbose_name="Status da coordenação",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )

    class Meta:
        verbose_name = "Decisão Coordenada"
        verbose_name_plural = "Decisões Coordenadas"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["municipio_id", "analysis_date"],
                name="intel_dec_mun_date_idx",
            ),
            models.Index(
                fields=["coordinator_version", "policy_version"],
                name="intel_dec_versions_idx",
            ),
        ]

    def __str__(self):
        return str(self.coordination_id)
