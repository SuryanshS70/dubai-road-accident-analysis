"""The four class methods (DT, K-NN, Naive Bayes, SVM) and the proposed HASC model."""
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import BaggingClassifier
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.naive_bayes import CategoricalNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from . import config as C
from .metrics import five_metrics

CV = StratifiedKFold(n_splits=5, shuffle=True, random_state=C.SEED)


def stratified_sample(y, n, seed=C.SEED):
    idx = np.arange(len(y))
    if n >= len(y):
        return idx
    rng = np.random.default_rng(seed)
    out = []
    for cls in np.unique(y):
        ci = idx[y == cls]
        out.append(rng.choice(ci, size=int(round(n * len(ci) / len(y))), replace=False))
    return np.sort(np.concatenate(out))


def balanced_sample(y, n, seed=C.SEED):
    """Equal numbers of Minor and Serious (random undersampling) for K-NN."""
    rng = np.random.default_rng(seed)
    half = n // 2
    idx = np.arange(len(y))
    return np.sort(np.concatenate([rng.choice(idx[y == c], size=min(half, (y == c).sum()), replace=False) for c in (0, 1)]))


# ---- the four class methods. Each one handles the 13% Serious imbalance in the way that fits it. ----

def make_baselines():
    return {
        "Decision Tree": (
            DecisionTreeClassifier(class_weight="balanced", random_state=C.SEED),
            {"max_depth": [6, 10, 14], "min_samples_leaf": [20, 100]}),
        "K-NN": (
            make_pipeline(StandardScaler(), KNeighborsClassifier(n_jobs=-1)),
            {"kneighborsclassifier__n_neighbors": [15, 35, 75]}),
        "Naive Bayes": (
            CategoricalNB(fit_prior=False),   # equal class priors = balanced
            {"alpha": [0.5, 1.0]}),
        "SVM": (
            make_pipeline(StandardScaler(), LinearSVC(class_weight="balanced", random_state=C.SEED, max_iter=5000)),
            {"linearsvc__C": [0.01, 0.1, 1.0]}),
    }


def tune(name, model, grid, X, y, log=print):
    """5-fold stratified cross-validation on a stratified sample of the training set, scored on F1."""
    if name == "K-NN":
        idx = balanced_sample(y, C.TUNE_SAMPLE // 2)
    else:
        idx = stratified_sample(y, C.TUNE_SAMPLE)
    gs = GridSearchCV(model, grid, scoring="f1", cv=CV, n_jobs=-1)
    gs.fit(X.iloc[idx], y[idx])
    log(f"  {name}: best {gs.best_params_}  (CV F1 = {gs.best_score_:.3f})")
    return gs.best_estimator_, gs.best_params_, gs.best_score_


def fit_predict(name, model, Xtr, ytr, Xte):
    t0 = time.perf_counter()
    if name == "K-NN":
        idx = balanced_sample(ytr, C.KNN_TRAIN_SAMPLE)
        model.fit(Xtr.iloc[idx], ytr[idx])
    else:
        model.fit(Xtr, ytr)
    t_fit = time.perf_counter() - t0
    t0 = time.perf_counter()
    pred = model.predict(Xte)
    t_pred = time.perf_counter() - t0
    return model, pred, t_fit, t_pred


# ---- proposed method ----

class HASC:
    """Hotspot-Aware Severity Classifier.

    Stage 1 (DBSCAN hotspots) and stage 2 (hotspot features) are built in hotspots.py.
    Stage 3, here: a cost-sensitive bagging ensemble of decision trees, with a decision
    threshold tuned for F1 on the last training year (a temporal validation set).
    """

    def __init__(self, n_estimators=40, max_depth=14, min_samples_leaf=50, seed=C.SEED):
        self.params = dict(n_estimators=n_estimators, max_depth=max_depth, min_samples_leaf=min_samples_leaf)
        self.seed = seed

    def _model(self):
        tree = DecisionTreeClassifier(max_depth=self.params["max_depth"], min_samples_leaf=self.params["min_samples_leaf"],
                                      class_weight="balanced", random_state=self.seed)
        return BaggingClassifier(estimator=tree, n_estimators=self.params["n_estimators"], max_samples=0.5,
                                 n_jobs=-1, random_state=self.seed)

    def tune_threshold(self, X, y, is_valid):
        """Fit on earlier years, pick the threshold that maximises F1 on the validation year."""
        m = self._model().fit(X[~is_valid], y[~is_valid])
        p = m.predict_proba(X[is_valid])[:, 1]
        grid = np.round(np.arange(0.30, 0.86, 0.01), 2)
        f1s = [five_metrics(y[is_valid], (p >= t).astype(int))["F1"] for t in grid]
        self.threshold_ = float(grid[int(np.argmax(f1s))])
        self.threshold_curve_ = pd.DataFrame({"threshold": grid, "F1": f1s})
        return self

    def fit(self, X, y):
        self.model_ = self._model().fit(X, y)
        return self

    def predict_proba(self, X):
        return self.model_.predict_proba(X)[:, 1]

    def predict(self, X):
        return (self.predict_proba(X) >= self.threshold_).astype(int)

    def feature_importance(self, columns):
        imp = np.mean([t.feature_importances_ for t in self.model_.estimators_], axis=0)
        return pd.Series(imp, index=columns).sort_values(ascending=False)
