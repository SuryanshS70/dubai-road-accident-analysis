"""The five evaluation metrics from the course (Classification and Evaluation Metrics slides).

Positive class = Serious collision.
"""
import numpy as np
from sklearn.metrics import confusion_matrix

METRICS = ["Accuracy", "Precision", "Recall", "Specificity", "F1"]


def five_metrics(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    acc = (tp + tn) / (tp + tn + fp + fn)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0           # sensitivity / TPR
    spec = tn / (tn + fp) if tn + fp else 0.0          # TNR
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"Accuracy": acc, "Precision": prec, "Recall": rec, "Specificity": spec, "F1": f1,
            "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn)}


def confusion(y_true, y_pred):
    return confusion_matrix(y_true, y_pred, labels=[0, 1])
