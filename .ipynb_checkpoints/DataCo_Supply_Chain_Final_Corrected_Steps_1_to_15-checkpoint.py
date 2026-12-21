# ============================================================
# DATACO SUPPLY CHAIN CAPSTONE
# COMPLETE PYTHON SCRIPT - STEPS 1 TO 15
#
# Run this script from top to bottom in Jupyter Notebook or
# save it as a .py file and run it in your Python environment.
#
# Keep DataCoSupplyChainDataset.csv in the same folder.
#
# MySQL tables created:
#   1. raw_data
#   2. shipping_mode_predictions
#
# Install required packages once if they are missing:
# %pip install pandas numpy matplotlib seaborn scipy sqlalchemy pymysql scikit-learn imbalanced-learn xgboost catboost
# ============================================================


# ============================================================
# IMPORT LIBRARIES
# ============================================================

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display

from getpass import getpass
from scipy import stats

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.preprocessing import OneHotEncoder, LabelEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from imblearn.over_sampling import SMOTENC
from imblearn.pipeline import Pipeline

from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    cohen_kappa_score,
    matthews_corrcoef,
    classification_report,
    confusion_matrix
)

sns.set_style("whitegrid")
np.random.seed(10)


# ============================================================
# STEP 1 - CONNECT TO MYSQL AND LOAD DATA
# ============================================================

mysql_user = "root"
mysql_password = getpass("Enter MySQL password: ")
mysql_host = "localhost"
mysql_port = 3306
database_name = "supply_chain"

# URL.create safely handles special characters in the password.
server_url = URL.create(
    drivername="mysql+pymysql",
    username=mysql_user,
    password=mysql_password,
    host=mysql_host,
    port=mysql_port
)

server_engine = create_engine(server_url)

with server_engine.connect() as connection:
    connection.execute(text(f"CREATE DATABASE IF NOT EXISTS `{database_name}`"))

database_url = URL.create(
    drivername="mysql+pymysql",
    username=mysql_user,
    password=mysql_password,
    host=mysql_host,
    port=mysql_port,
    database=database_name
)

db_engine = create_engine(database_url)

# Read the CSV file.
df = pd.read_csv(
    "DataCoSupplyChainDataset.csv",
    encoding="latin-1"
)

# Standardise column names before selecting or dropping columns.
df.columns = (
    df.columns
    .str.replace(" ", "_", regex=False)
    .str.replace("(", "", regex=False)
    .str.replace(")", "", regex=False)
)

# Convert date columns into proper datetime format.
date_cols = [
    "order_date_DateOrders",
    "shipping_date_DateOrders"
]

for col in date_cols:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

# Remove personal or unnecessary descriptive columns.
columns_to_drop = [
    "Customer_Email",
    "Customer_Password",
    "Customer_Fname",
    "Customer_Lname",
    "Customer_Street",
    "Product_Description",
    "Product_Image"
]

df.drop(columns=columns_to_drop, errors="ignore", inplace=True)

# Confirm that the columns required for modelling are available.
required_columns = [
    "Order_Item_Id",
    "Order_Id",
    "Sales",
    "Order_Item_Discount",
    "Order_Item_Product_Price",
    "Order_Item_Quantity",
    "Order_Region",
    "Market",
    "Customer_Segment",
    "Shipping_Mode"
]

missing_required_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_required_columns:
    raise ValueError(
        "The CSV is missing required columns: "
        + ", ".join(missing_required_columns)
    )

print("Dataset loaded successfully.")
print("Dataset shape:", df.shape)

if date_cols:
    available_date_cols = [col for col in date_cols if col in df.columns]
    if available_date_cols:
        print("Missing/invalid date values:")
        display(df[available_date_cols].isnull().sum())

# Save the cleaned full dataset to MySQL.
df.to_sql(
    name="raw_data",
    con=db_engine,
    if_exists="replace",
    index=False,
    chunksize=10000
)

print("Full dataset saved to MySQL table: raw_data")
display(df.head())


# ============================================================
# STEP 2 - UNDERSTAND THE DATASET
# ============================================================

print("Dataset shape:", df.shape)
print("\nColumn names:")
print(df.columns.tolist())

print("\nData types:")
display(df.dtypes)

print("\nDuplicate rows:", df.duplicated().sum())

print("\nMissing values:")
display(df.isnull().sum())

print("\nSummary statistics:")
display(df.describe(include="all").transpose())


# ============================================================
# STEP 3 - SELECT COLUMNS AND HANDLE MISSING VALUES
# ============================================================

num_cols = [
    "Sales",
    "Order_Item_Discount",
    "Order_Item_Product_Price",
    "Order_Item_Quantity"
]

cat_cols = [
    "Order_Region",
    "Market",
    "Customer_Segment"
]

target_col = "Shipping_Mode"

# Keep IDs for grouping and final prediction output.
# Do not use IDs as model input features.
df_clean = df[
    ["Order_Item_Id", "Order_Id"]
    + num_cols
    + cat_cols
    + [target_col]
].copy()

# Convert numerical columns safely.
for col in num_cols:
    df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")

print("Missing values before cleaning:")
display(df_clean.isnull().sum())

# Fill numerical missing values with the median.
for col in num_cols:
    median_value = df_clean[col].median()
    if pd.isna(median_value):
        median_value = 0
    df_clean[col] = df_clean[col].fillna(median_value)

# Fill categorical missing values with the mode.
for col in cat_cols:
    mode_values = df_clean[col].mode(dropna=True)
    fill_value = mode_values.iloc[0] if not mode_values.empty else "Unknown"
    df_clean[col] = df_clean[col].fillna(fill_value)

# The target cannot be imputed, so remove rows with a missing target.
df_clean.dropna(subset=[target_col], inplace=True)

# Remove rows without identifiers needed for grouping/output.
df_clean.dropna(subset=["Order_Item_Id", "Order_Id"], inplace=True)

print("Missing values after cleaning:")
display(df_clean.isnull().sum())

print("Cleaned dataset shape:", df_clean.shape)


# ============================================================
# STEP 4 - EXPLORATORY DATA ANALYSIS
# ============================================================

print("Numerical summary:")
display(df_clean[num_cols].describe())

# Numerical feature distributions.
for col in num_cols:
    plt.figure(figsize=(8, 4))
    sns.histplot(data=df_clean, x=col, kde=True)
    plt.title(f"Distribution of {col}")
    plt.tight_layout()
    plt.show()

# Numerical feature outliers.
for col in num_cols:
    plt.figure(figsize=(8, 3))
    sns.boxplot(data=df_clean, x=col)
    plt.title(f"Outlier Check - {col}")
    plt.tight_layout()
    plt.show()

# Categorical feature distributions.
for col in cat_cols:
    print(f"\nValue counts for {col}:")
    display(df_clean[col].value_counts())

    plt.figure(figsize=(10, 4))
    sns.countplot(data=df_clean, x=col)
    plt.title(f"Distribution of {col}")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.show()

# Target distribution.
print("\nShipping Mode Distribution:")
display(df_clean[target_col].value_counts())

plt.figure(figsize=(8, 4))
sns.countplot(data=df_clean, x=target_col)
plt.title("Shipping Mode Distribution")
plt.xticks(rotation=20)
plt.tight_layout()
plt.show()


# ============================================================
# STEP 5 - STATISTICAL TESTING
# ============================================================

# Chi-square tests for categorical features.
print("CHI-SQUARE TESTS")

for col in cat_cols:
    contingency_table = pd.crosstab(
        df_clean[col],
        df_clean[target_col]
    )

    chi2, p_value, degrees_of_freedom, expected = (
        stats.chi2_contingency(contingency_table)
    )

    print(
        f"{col} | Chi-square: {chi2:.4f} "
        f"| P-value: {p_value:.6g}"
    )

# One-way ANOVA tests for numerical features.
print("\nONE-WAY ANOVA TESTS")

for col in num_cols:
    groups_for_test = [
        group[col].dropna().values
        for _, group in df_clean.groupby(target_col)
    ]

    groups_for_test = [
        group for group in groups_for_test if len(group) > 0
    ]

    if len(groups_for_test) >= 2:
        f_value, p_value = stats.f_oneway(*groups_for_test)

        print(
            f"{col} | F-value: {f_value:.4f} "
            f"| P-value: {p_value:.6g}"
        )
    else:
        print(f"{col}: Not enough groups for ANOVA.")


# ============================================================
# STEP 6 - STRATIFIED GROUP TRAIN-TEST SPLIT BY ORDER_ID
# ============================================================

x = df_clean[num_cols + cat_cols]
y = df_clean[target_col]
groups = df_clean["Order_Id"]

# Group split prevents items from the same order appearing in both
# training and testing data.
splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=10
)

train_index, test_index = next(
    splitter.split(x, y, groups=groups)
)

xtrain = x.iloc[train_index].copy()
xtest = x.iloc[test_index].copy()

ytrain = y.iloc[train_index].copy()
ytest = y.iloc[test_index].copy()

group_train = groups.iloc[train_index].copy()
group_test = groups.iloc[test_index].copy()

print("Training feature shape:", xtrain.shape)
print("Testing feature shape:", xtest.shape)

common_orders = set(group_train).intersection(set(group_test))
print("Common Order_Id values between train and test:", len(common_orders))

print("\nTraining class counts:")
display(ytrain.value_counts())

print("\nTesting class counts:")
display(ytest.value_counts())


# ============================================================
# STEP 7 - APPLY SMOTENC TO TRAINING DATA ONLY
# ============================================================

# Identify the positions of categorical columns.
cat_indices = [
    xtrain.columns.get_loc(col)
    for col in cat_cols
]

smote = SMOTENC(
    categorical_features=cat_indices,
    random_state=10
)

# Resample training data only.
xtrain_bal, ytrain_bal = smote.fit_resample(
    xtrain,
    ytrain
)

print("Class counts before SMOTENC:")
display(ytrain.value_counts())

print("\nClass counts after SMOTENC:")
display(pd.Series(ytrain_bal).value_counts())

fig, axes = plt.subplots(1, 2, figsize=(12, 4))

sns.countplot(x=ytrain, ax=axes[0])
axes[0].set_title("Before SMOTENC")
axes[0].tick_params(axis="x", rotation=20)

sns.countplot(x=ytrain_bal, ax=axes[1])
axes[1].set_title("After SMOTENC")
axes[1].tick_params(axis="x", rotation=20)

plt.tight_layout()
plt.show()


# ============================================================
# STEP 8 - ONE-HOT ENCODING FOR XGBOOST AND CATBOOST
# ============================================================

# Only the three categorical columns are one-hot encoded.
# The four numerical columns remain numerical.
xtrain_bal_encoded = pd.get_dummies(
    xtrain_bal,
    columns=cat_cols
)

xtest_encoded = pd.get_dummies(
    xtest,
    columns=cat_cols
)

# Align test columns to training columns.
xtest_encoded = xtest_encoded.reindex(
    columns=xtrain_bal_encoded.columns,
    fill_value=0
)

print("Balanced encoded training shape:", xtrain_bal_encoded.shape)
print("Encoded testing shape:", xtest_encoded.shape)


# ============================================================
# STEP 9 - LOGISTIC REGRESSION HYPERPARAMETER TUNING
# ============================================================

# OneHotEncoder is applied ONLY to categorical columns.
# remainder="passthrough" keeps numerical columns unchanged.
preprocess = ColumnTransformer(
    transformers=[
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            cat_cols
        )
    ],
    remainder="passthrough"
)

lr_pipeline = Pipeline(
    steps=[
        (
            "smote",
            SMOTENC(
                categorical_features=cat_indices,
                random_state=10
            )
        ),
        ("encoder", preprocess),
        ("scaler", StandardScaler(with_mean=False)),
        (
            "model",
            LogisticRegression(
                random_state=10,
                solver="lbfgs",
                max_iter=1000
            )
        )
    ]
)

# Tune regularisation strength rather than only changing max_iter.
# Smaller C means stronger regularisation.
lr_params = {
    "model__C": [0.01, 0.1, 1, 10]
}

group_cv = StratifiedGroupKFold(
    n_splits=3,
    shuffle=True,
    random_state=10
)

grid_lr = GridSearchCV(
    estimator=lr_pipeline,
    param_grid=lr_params,
    cv=group_cv,
    scoring="balanced_accuracy",
    n_jobs=1,
    verbose=1
)

grid_lr.fit(
    xtrain,
    ytrain,
    groups=group_train
)

print("Logistic Regression best parameters:", grid_lr.best_params_)
print(
    "Logistic Regression best CV balanced accuracy:",
    grid_lr.best_score_
)

model1 = grid_lr.best_estimator_


# ============================================================
# STEP 10 - RANDOM FOREST HYPERPARAMETER TUNING
# ============================================================

rf_pipeline = Pipeline(
    steps=[
        (
            "smote",
            SMOTENC(
                categorical_features=cat_indices,
                random_state=10
            )
        ),
        ("encoder", preprocess),
        (
            "model",
            RandomForestClassifier(
                random_state=10,
                n_jobs=-1
            )
        )
    ]
)

rf_params = {
    "model__n_estimators": [100, 150],
    "model__max_depth": [8, 10]
}

group_cv = StratifiedGroupKFold(
    n_splits=3,
    shuffle=True,
    random_state=10
)

grid_rf = GridSearchCV(
    estimator=rf_pipeline,
    param_grid=rf_params,
    cv=group_cv,
    scoring="balanced_accuracy",
    n_jobs=1,
    verbose=1
)

grid_rf.fit(
    xtrain,
    ytrain,
    groups=group_train
)

print("Random Forest best parameters:", grid_rf.best_params_)
print(
    "Random Forest best CV balanced accuracy:",
    grid_rf.best_score_
)

model2 = grid_rf.best_estimator_


# ============================================================
# STEP 11 - BUILD THE FOUR MODELS
# ============================================================

# Models from Steps 9 and 10.
model1 = grid_lr.best_estimator_
model2 = grid_rf.best_estimator_

# Encode target labels for XGBoost and CatBoost.
label_encoder = LabelEncoder()
ytrain_bal_encoded = label_encoder.fit_transform(ytrain_bal)

number_of_classes = len(label_encoder.classes_)

# XGBoost - no hyperparameter tuning.
model3 = XGBClassifier(
    n_estimators=150,
    max_depth=6,
    learning_rate=0.1,
    objective="multi:softprob",
    num_class=number_of_classes,
    random_state=10,
    eval_metric="mlogloss",
    n_jobs=-1
)

model3.fit(
    xtrain_bal_encoded,
    ytrain_bal_encoded
)

# CatBoost - no hyperparameter tuning.
model4 = CatBoostClassifier(
    iterations=150,
    depth=6,
    learning_rate=0.1,
    loss_function="MultiClass",
    verbose=0,
    random_seed=10,
    thread_count=-1
)

model4.fit(
    xtrain_bal_encoded,
    ytrain_bal_encoded
)

models = {
    "Logistic Regression": model1,
    "Random Forest": model2,
    "XGBoost": model3,
    "CatBoost": model4
}

print("All four models have been trained.")


# ============================================================
# STEP 12 - MODEL EVALUATION
# ============================================================

# Logistic Regression and Random Forest use the original columns.
lr_pred = model1.predict(xtest)
rf_pred = model2.predict(xtest)

# XGBoost and CatBoost use one-hot encoded columns.
xgb_pred_encoded = np.asarray(
    model3.predict(xtest_encoded)
).reshape(-1).astype(int)

cat_pred_encoded = np.asarray(
    model4.predict(xtest_encoded)
).reshape(-1).astype(int)

# Convert encoded predictions back to shipping-mode names.
xgb_pred = label_encoder.inverse_transform(xgb_pred_encoded)
cat_pred = label_encoder.inverse_transform(cat_pred_encoded)

predictions = {
    "Logistic Regression": lr_pred,
    "Random Forest": rf_pred,
    "XGBoost": xgb_pred,
    "CatBoost": cat_pred
}

results = []

for model_name, model_predictions in predictions.items():
    results.append(
        {
            "Model": model_name,
            "Accuracy": accuracy_score(ytest, model_predictions),
            "Balanced Accuracy": balanced_accuracy_score(
                ytest, model_predictions
            ),
            "Macro F1 Score": f1_score(
                ytest,
                model_predictions,
                average="macro",
                zero_division=0
            ),
            "Weighted F1 Score": f1_score(
                ytest,
                model_predictions,
                average="weighted",
                zero_division=0
            ),
            "Cohen Kappa": cohen_kappa_score(
                ytest, model_predictions
            ),
            "MCC": matthews_corrcoef(
                ytest, model_predictions
            )
        }
    )

model_results = (
    pd.DataFrame(results)
    .sort_values(
        by="Macro F1 Score",
        ascending=False
    )
    .reset_index(drop=True)
)

print("MODEL EVALUATION RESULTS:")
display(model_results)

# Majority-class baseline for comparison.
majority_class = ytrain.mode().iloc[0]

baseline_predictions = np.repeat(
    majority_class,
    len(ytest)
)

print("Majority class:", majority_class)
print(
    "Baseline Accuracy:",
    accuracy_score(ytest, baseline_predictions)
)
print(
    "Baseline Balanced Accuracy:",
    balanced_accuracy_score(ytest, baseline_predictions)
)
print(
    "Baseline Macro F1:",
    f1_score(
        ytest,
        baseline_predictions,
        average="macro",
        zero_division=0
    )
)


# ============================================================
# STEP 13 - CLASSIFICATION REPORT AND CONFUSION MATRIX
# ============================================================

class_names = label_encoder.classes_

for model_name, model_predictions in predictions.items():
    print("\n" + "=" * 55)
    print(model_name)
    print("=" * 55)

    print(
        classification_report(
            ytest,
            model_predictions,
            labels=class_names,
            zero_division=0
        )
    )

    cm = confusion_matrix(
        ytest,
        model_predictions,
        labels=class_names
    )

    plt.figure(figsize=(7, 5))

    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=class_names,
        yticklabels=class_names
    )

    plt.title(f"{model_name} - Confusion Matrix")
    plt.xlabel("Predicted Shipping Mode")
    plt.ylabel("Actual Shipping Mode")
    plt.tight_layout()
    plt.show()


# ============================================================
# STEP 14 - XGBOOST FEATURE IMPORTANCE
# ============================================================

feature_importance = pd.DataFrame(
    {
        "Feature": xtrain_bal_encoded.columns,
        "Importance": model3.feature_importances_
    }
).sort_values(
    by="Importance",
    ascending=False
).reset_index(drop=True)

print("XGBoost Feature Importance:")
display(feature_importance)

plt.figure(figsize=(10, 6))

sns.barplot(
    data=feature_importance.head(15),
    x="Importance",
    y="Feature"
)

plt.title("Top 15 XGBoost Feature Importances")
plt.tight_layout()
plt.show()


# ============================================================
# STEP 15 - SELECT BEST MODEL AND CREATE MYSQL PREDICTION TABLE
# ============================================================

# Select the model with the highest Macro F1 Score from Step 12.
# This avoids hard-coding XGBoost as the best model.
best_model_name = model_results.loc[0, "Model"]
best_model = models[best_model_name]

print("Selected model:", best_model_name)
print("Selection criterion: highest Macro F1 Score")

# Select the correct test input format for the chosen model.
if best_model_name in ["Logistic Regression", "Random Forest"]:
    final_input = xtest
else:
    final_input = xtest_encoded

# Generate predictions.
final_predictions_raw = best_model.predict(final_input)

# Decode XGBoost/CatBoost integer predictions to shipping-mode labels.
if best_model_name in ["XGBoost", "CatBoost"]:
    final_predictions = label_encoder.inverse_transform(
        np.asarray(final_predictions_raw).reshape(-1).astype(int)
    )
else:
    final_predictions = np.asarray(final_predictions_raw).reshape(-1)

# Get the highest predicted class probability for each row.
prediction_confidence = best_model.predict_proba(final_input).max(axis=1)

# Use the original row indexes to retrieve the matching IDs.
test_rows = df_clean.loc[xtest.index]

prediction_table = pd.DataFrame(
    {
        "Order_Item_Id": test_rows["Order_Item_Id"].to_numpy(),
        "Order_Id": test_rows["Order_Id"].to_numpy(),
        "Actual_Shipping_Mode": ytest.to_numpy(),
        "Predicted_Shipping_Mode": final_predictions,
        "Prediction_Confidence": prediction_confidence
    }
)

prediction_table["Prediction_Match"] = (
    prediction_table["Actual_Shipping_Mode"]
    == prediction_table["Predicted_Shipping_Mode"]
).astype(int)

prediction_table["Selected_Model"] = best_model_name

print("PREDICTION TABLE:")
display(prediction_table.head(10))

print("Total predictions:", len(prediction_table))
print(
    "Unique Order_Item_Id values:",
    prediction_table["Order_Item_Id"].nunique()
)
print(
    "Missing values in prediction table:",
    prediction_table.isnull().sum().sum()
)
print(
    "Selected model test accuracy:",
    prediction_table["Prediction_Match"].mean()
)

# Save held-out test predictions to MySQL.
prediction_table.to_sql(
    name="shipping_mode_predictions",
    con=db_engine,
    if_exists="replace",
    index=False,
    chunksize=5000
)

print(
    "Prediction table saved successfully to MySQL: "
    "shipping_mode_predictions"
)

# Verify that the table was created.
saved_predictions = pd.read_sql(
    "SELECT * FROM shipping_mode_predictions LIMIT 10",
    con=db_engine
)

display(saved_predictions)

print("\nCAPSTONE STEPS 1 TO 15 COMPLETED.")
