"""Execução SDP isolada: cada processo recebe warehouse local novo."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def run_local_pipeline(input_path: Path, output_root: Path) -> Path:
    """Materializa Parquet em diretório novo e preserva log para auditoria.

    Não limpa warehouses existentes. O run completo em warehouse vazio evita a
    colisão de localizações gerenciadas do catálogo em memória do Spark 4.2.
    """
    executable = shutil.which("spark-pipelines")
    if executable is None:
        raise ValueError("spark-pipelines indisponível no ambiente")
    pipeline_sources = Path(__file__).resolve().parents[4] / "pipelines"
    if not pipeline_sources.is_dir():
        raise ValueError("fontes SDP ausentes da instalação local")
    output_root.mkdir(parents=True, exist_ok=True)
    workspace = Path(tempfile.mkdtemp(prefix="sdp-", dir=output_root.resolve()))
    (workspace / "pipelines").symlink_to(pipeline_sources, target_is_directory=True)
    spec = workspace / "pipeline.yml"
    spec.write_text(
        "name: dataops_ai_experiment\ndatabase: default\n"
        f"storage: {workspace.as_uri()}/storage\n"
        "libraries:\n  - glob:\n      include: pipelines/**\n"
        "configuration:\n  spark.sql.shuffle.partitions: '1'\n"
    )
    environment = os.environ.copy()
    environment["SPARK_LOCAL_IP"] = "127.0.0.1"
    environment["DATAOPS_AI_INPUT_PATH"] = str(input_path.resolve())
    with (workspace / "spark.log").open("w") as log:
        result = subprocess.run(
            [executable, "run", "--spec", str(spec), "--full-refresh-all"],
            cwd=workspace,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=180,
        )
    if result.returncode:
        raise RuntimeError(f"SDP falhou; consulte {workspace / 'spark.log'}")
    return workspace / "spark-warehouse"
