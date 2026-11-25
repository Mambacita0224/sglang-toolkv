#!/usr/bin/env python3
"""Train the existing latency model with an additional P95 quantile."""

from __future__ import annotations

import train_latency_model

train_latency_model.ALPHAS = (*train_latency_model.ALPHAS, 0.95)


if __name__ == "__main__":
    train_latency_model.main()
