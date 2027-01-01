"""Utility functions and helpers."""


def __getattr__(name):
    if name == "HeartDiseaseDataPreprocessor":
        from .data_preprocessing import HeartDiseaseDataPreprocessor

        return HeartDiseaseDataPreprocessor
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["HeartDiseaseDataPreprocessor"]
