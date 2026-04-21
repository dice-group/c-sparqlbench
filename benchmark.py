import pandas as pd
df = pd.read_csv("sparql.csv")

##### COUNT queries #######
count_df = df[df['text'].str.contains(r'\bcount\s*\(', case=False, regex=True)]
print(f"COUNT queries: {len(count_df)}")
#print(count_df.head())
# Rename column from 'text' to 'queries'
count_df = count_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
count_df = count_df.reset_index(drop=True)
# Save to CSV without index
count_df.to_csv('count_queries.csv', index=False)

#### MIN queries ###
min_df = df[df['text'].str.contains(r'\bmin\s*\(', case=False, regex=True)]
print(f"MIN queries: {len(min_df)}")
#print(min_df.head())
# Rename column from 'text' to 'queries'
min_df = min_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
min_df = min_df.reset_index(drop=True)
# Save to CSV without index
min_df.to_csv('min_queries.csv', index=False)

##### MAX queries #######
max_df = df[df['text'].str.contains(r'\bmax\s*\(', case=False, regex=True)]
print(f"MAX queries: {len(max_df)}")
#print(max_df.head())
# Rename column from 'text' to 'queries'
max_df = max_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
max_df = max_df.reset_index(drop=True)
# Save to CSV without index
max_df.to_csv('max_queries.csv', index=False)

##### GROUP_CONCAT queries #######
group_concat_df = df[df['text'].str.contains(r'\bgroup_concat\s*\(', case=False, regex=True)]
print(f"GROUP_CONCAT queries: {len(group_concat_df)}")
# Rename column from 'text' to 'queries'
group_concat_df = group_concat_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
group_concat_df = group_concat_df.reset_index(drop=True)
# Save to CSV without index
group_concat_df.to_csv('group_concat_queries.csv', index=False)

##### SAMPLE queries #######
sample_df = df[df['text'].str.contains(r'\bsample\s*\(', case=False, regex=True)]
print(f"SAMPLE queries: {len(sample_df)}")
# Rename column from 'text' to 'queries'
sample_df = sample_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
sample_df = sample_df.reset_index(drop=True)
# Save to CSV without index
sample_df.to_csv('sample_queries.csv', index=False)

##### AVG queries #######
avg_df = df[df['text'].str.contains(r'\bavg\s*\(', case=False, regex=True)]
print(f"AVG queries: {len(avg_df)}")
# Rename column from 'text' to 'queries'
avg_df = avg_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
avg_df = avg_df.reset_index(drop=True)
# Save to CSV without index
avg_df.to_csv('avg_queries.csv', index=False)

##### SUM queries #######
sum_df = df[df['text'].str.contains(r'\bsum\s*\(', case=False, regex=True)]
print(f"SUM queries: {len(sum_df)}")
# Rename column from 'text' to 'queries'
sum_df = sum_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
sum_df = sum_df.reset_index(drop=True)
# Save to CSV without index
sum_df.to_csv('sum_queries.csv', index=False)

##### GROUP BY queries #######
group_by_df = df[df['text'].str.contains(r'\bgroup\s+by\b', case=False, regex=True)]
print(f"GROUP BY queries: {len(group_by_df)}")
# Rename column from 'text' to 'queries'
group_by_df = group_by_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
group_by_df = group_by_df.reset_index(drop=True)
# Save to CSV without index
group_by_df.to_csv('group_by_queries.csv', index=False)

##### HAVING queries #######
having_df = df[df['text'].str.contains(r'\bhaving\s+\(', case=False, regex=True)]
print(f"HAVING queries: {len(having_df)}")
# Rename column from 'text' to 'queries'
having_df = having_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
having_df = having_df.reset_index(drop=True)
# Save to CSV without index
having_df.to_csv('having_queries.csv', index=False)

##### ORDER BY queries #######
order_by_df = df[df['text'].str.contains(r'\border\s+by\b', case=False, regex=True)]
print(f"ORDER BY queries: {len(order_by_df)}")
# Rename column from 'text' to 'queries'
order_by_df = order_by_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
order_by_df = order_by_df.reset_index(drop=True)
# Save to CSV without index
order_by_df.to_csv('order_by_queries.csv', index=False)

##### LIMIT queries #######
limit_df = df[df['text'].str.contains(r'\blimit\s+\d+', case=False, regex=True)]
print(f"LIMIT queries: {len(limit_df)}")
# Rename column from 'text' to 'queries'
limit_df = limit_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
limit_df = limit_df.reset_index(drop=True)
# Save to CSV without index
limit_df.to_csv('limit_queries.csv', index=False)

##### OFFSET queries #######
offset_df = df[df['text'].str.contains(r'\boffset\s+\d+', case=False, regex=True)]
print(f"OFFSET queries: {len(offset_df)}")
# Rename column from 'text' to 'queries'
offset_df = offset_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
offset_df = offset_df.reset_index(drop=True)
# Save to CSV without index
offset_df.to_csv('offset_queries.csv', index=False)

##### DISTINCT queries #######
distinct_df = df[df['text'].str.contains(r'select\s+distinct\s+[^{}]+', case=False, regex=True)]
print(f"DISTINCT queries: {len(distinct_df)}")
# Rename column from 'text' to 'queries'
distinct_df = distinct_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
distinct_df = distinct_df.reset_index(drop=True)
# Save to CSV without index
distinct_df.to_csv('distinct_queries.csv', index=False)

##### REDUCED queries #######
reduced_df = df[df['text'].str.contains(r'\b(?:select|construct|describe)\s+reduced\b', case=False, regex=True)]
print(f"REDUCED queries: {len(reduced_df)}")
# Rename column from 'text' to 'queries'
reduced_df = reduced_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
reduced_df = reduced_df.reset_index(drop=True)
# Save to CSV without index
reduced_df.to_csv('reduced_queries.csv', index=False)

##### OPTIONAL queries #######
optional_df = df[df['text'].str.contains(r'\boptional\b', case=False, regex=True)]
print(f"OPTIONAL queries: {len(optional_df)}")
# Rename column from 'text' to 'queries'
optional_df = optional_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
optional_df = optional_df.reset_index(drop=True)
# Save to CSV without index
optional_df.to_csv('optional_queries.csv', index=False)

##### UNION queries #######
union_df = df[df['text'].str.contains(r'\bunion\b', case=False, regex=True)]
print(f"UNION queries: {len(union_df)}")
# Rename column from 'text' to 'queries'
union_df = union_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
union_df = union_df.reset_index(drop=True)
# Save to CSV without index
union_df.to_csv('union_queries.csv', index=False)

##### GRAPH queries #######
graph_df = df[df['text'].str.contains(r'\bgraph\s+', case=False, regex=True)]
print(f"GRAPH queries: {len(graph_df)}")
# Rename column from 'text' to 'queries'
graph_df = graph_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
graph_df = graph_df.reset_index(drop=True)
# Save to CSV without index
graph_df.to_csv('graph_queries.csv', index=False)

##### SERVICE (not SILENT) queries #######
service_not_silent_df = df[df['text'].str.contains(r'\bservice', case=False, regex=True) & ~df['text'].str.contains(r'\bsilent\b', case=False, regex=True)]
print(f"SERVICE (not SILENT) queries: {len(service_not_silent_df)}")
# Rename column from 'text' to 'queries'
service_not_silent_df = service_not_silent_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
service_not_silent_df = service_not_silent_df.reset_index(drop=True)
# Save to CSV without index
service_not_silent_df.to_csv('service_not_silent_queries.csv', index=False)

##### SERVICE SILENT queries #######
service_silent_df = df[df['text'].str.contains(r'\bservice', case=False, regex=True) & df['text'].str.contains(r'\bsilent\b', case=False, regex=True)]
print(f"SERVICE-SILENT queries: {len(service_silent_df)}")
# Rename column from 'text' to 'queries'
service_silent_df = service_silent_df.rename(columns={'text': 'queries'})
# Reset index to start from zero
service_silent_df = service_silent_df.reset_index(drop=True)
# Save to CSV without index
service_silent_df.to_csv('service_silent_queries.csv', index=False)
