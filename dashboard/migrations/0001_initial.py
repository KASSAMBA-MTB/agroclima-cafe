from django.db import migrations, models
import uuid


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="CoordinatedDecision",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "coordination_id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        unique=True,
                        verbose_name="ID da coordenação",
                    ),
                ),
                ("coordinator_version", models.CharField(max_length=32, verbose_name="Versão do Coordinator")),
                ("policy_version", models.CharField(max_length=32, verbose_name="Versão da política")),
                ("municipio_id", models.CharField(blank=True, max_length=64, null=True, verbose_name="ID do município")),
                ("municipio_nome", models.CharField(blank=True, max_length=150, null=True, verbose_name="Município")),
                ("analysis_date", models.DateTimeField(blank=True, null=True, verbose_name="Data/hora da análise")),
                ("reference_time", models.DateTimeField(blank=True, null=True, verbose_name="Data/hora de referência")),
                ("rule_results", models.JSONField(default=list, verbose_name="Resultados das regras")),
                ("coordinated_results", models.JSONField(default=list, verbose_name="Resultados coordenados")),
                ("explainability", models.JSONField(default=dict, verbose_name="Explicabilidade")),
                ("context_snapshot", models.JSONField(default=dict, verbose_name="Contexto da execução")),
                ("coordination_status", models.CharField(default="coordinated", max_length=40, verbose_name="Status da coordenação")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Criado em")),
            ],
            options={
                "verbose_name": "Decisão Coordenada",
                "verbose_name_plural": "Decisões Coordenadas",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="coordinateddecision",
            index=models.Index(fields=["municipio_id", "analysis_date"], name="intel_dec_mun_date_idx"),
        ),
        migrations.AddIndex(
            model_name="coordinateddecision",
            index=models.Index(fields=["coordinator_version", "policy_version"], name="intel_dec_versions_idx"),
        ),
    ]
