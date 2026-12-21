import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import OneHotEncoder
import sqlite3
import os
import urllib.request

# 1. Загрузка и подготовка данных
local_filename = "german.data"

column_names = [
    'checking_status', 'duration', 'credit_history', 'purpose', 'credit_amount',
    'savings_status', 'employment', 'installment_commitment', 'personal_status',
    'other_parties', 'residence_since', 'property_magnitude', 'age',
    'other_payment_plans', 'housing', 'existing_credits', 'job', 'num_dependents',
    'own_telephone', 'foreign_worker', 'class'
]

df = pd.read_csv(local_filename, sep=' ', header=None, names=column_names)
df = df.dropna()
df['class'] = df['class'].map({1: 'Good', 2: 'Bad'})

print("Пропущенные значения:", df.isnull().sum().sum())
print(df.head(), "\n")

# 2. Анализ и кодирование
print(df.describe(), "\n")
print(df['class'].value_counts(), "\n")

categorical_cols = df.select_dtypes(include=['object', 'string']).columns.tolist()
categorical_cols.remove('class')

encoder = OneHotEncoder(sparse_output=False, drop='first')
encoded_data = encoder.fit_transform(df[categorical_cols])
encoded_df = pd.DataFrame(encoded_data, columns=encoder.get_feature_names_out(categorical_cols))

numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
df_encoded = pd.concat([df[numeric_cols], encoded_df, df['class']], axis=1)
df_encoded['class_numeric'] = df_encoded['class'].map({'Good': 1, 'Bad': 0})

print(df_encoded.head(3), "\n")

# 3. Исследование взаимосвязей
numeric_features = df[['duration', 'credit_amount', 'installment_commitment',
                       'residence_since', 'age', 'existing_credits', 'num_dependents']]
corr_matrix = numeric_features.corr()

print("Корреляция duration ↔ credit_amount:",
      f"{corr_matrix.loc['duration', 'credit_amount']:.4f}\n")

print("Средняя сумма кредита по целям (топ-5):")
print(df.groupby('purpose')['credit_amount'].mean().sort_values(ascending=False).head(5), "\n")

# 4. Визуализация 
sns.set_theme(style="whitegrid")

plt.figure(figsize=(8, 6))
sns.histplot(df['credit_amount'], bins=50, kde=True, color='skyblue')
plt.title('Распределение суммы кредита')
plt.xlabel('Сумма кредита')
plt.ylabel('Частота')
plt.savefig('plot_1_hist_credit_amount.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()

plt.figure(figsize=(8, 6))
sns.boxplot(x='class', y='credit_amount', data=df, palette='Set2', hue='class', legend=False)
plt.title('Сумма кредита по классу заёмщика')
plt.xlabel('Класс заёмщика')
plt.ylabel('Сумма кредита')
plt.savefig('plot_2_boxplot_class_amount.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()

plt.figure(figsize=(8, 6))
sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt=".2f", linewidths=0.5)
plt.title('Корреляция числовых признаков')
plt.savefig('plot_3_heatmap_correlation.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()

plt.figure(figsize=(8, 6))
purpose_counts = df['purpose'].value_counts().head(8)
sns.barplot(x=purpose_counts.values, y=purpose_counts.index, palette='viridis',
            hue=purpose_counts.index, legend=False)
plt.title('Топ-8 целей получения кредита')
plt.xlabel('Количество')
plt.ylabel('Цель кредита')
plt.savefig('plot_4_barplot_purpose.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()

# 5. Работа с SQLite
db_file = "german_credit.db"
if os.path.exists(db_file):
    os.remove(db_file)

conn = sqlite3.connect(db_file)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS credit_data (
    checking_status TEXT, duration INTEGER, credit_history TEXT,
    purpose TEXT, credit_amount REAL, savings_status TEXT,
    employment TEXT, age INTEGER, housing TEXT, job TEXT, class TEXT
)
''')
conn.commit()

df_to_sql = df[['checking_status', 'duration', 'credit_history', 'purpose',
                'credit_amount', 'savings_status', 'employment',
                'age', 'housing', 'job', 'class']]
df_to_sql.to_sql('credit_data', conn, if_exists='replace', index=False)

print("1. Первые 5 записей:")
print(pd.read_sql_query("SELECT * FROM credit_data LIMIT 5;", conn))

print("\n2. Средняя сумма кредита по целям (топ-5):")
print(pd.read_sql_query("""
    SELECT purpose, ROUND(AVG(credit_amount), 2) AS avg_amount, COUNT(*) AS count
    FROM credit_data
    GROUP BY purpose
    ORDER BY avg_amount DESC
    LIMIT 5;
""", conn))

print("\n3. Распределение заёмщиков по классу и типу жилья:")
print(pd.read_sql_query("""
    SELECT class, housing, COUNT(*) AS total_clients
    FROM credit_data
    GROUP BY class, housing
    ORDER BY class, total_clients DESC;
""", conn))

conn.close()
print("\nГотово. База данных: german_credit.db")