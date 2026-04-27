
#!/bin/bash

ENDPOINT="http://localhost:8890/sparql"

features=(
fn-abs
fn-divide
fn-multiply
fn-add
fn-subtract
fn-floor
fn-round
fn-contains
fn-replace
fn-str
fn-substr
fn-strlen
fn-strbefore
fn-strafter
fn-strstarts
fn-strends
fn-concat
fn-ucase
fn-lcase
fn-encode_for_uri
fn-strdt
fn-and
fn-or
fn-not
fn-eq
fn-sameTerm
fn-gt
fn-ge
fn-lt
fn-le
fn-ne
fn-now
fn-year
fn-month
fn-day
fn-hours
fn-minutes
fn-seconds
fn-isIRI
fn-iri
fn-isLiteral
fn-isBlank
fn-datatype
fn-isNumeric
fn-if
fn-coalesce
fn-regex
fn-langMatches
fn-in
fn-notin
fn-lang
fn-strlang
fn-bound
fn-exists
fn-notexists
)

echo "id,feature,count" > results.csv

i=1
for f in "${features[@]}"
do
query="SELECT (COUNT(DISTINCT ?text) AS ?count) WHERE { ?s <http://lsq.aksw.org/vocab#text> ?text . ?s <http://lsq.aksw.org/vocab#hasStructuralFeatures> ?sf . ?sf <http://lsq.aksw.org/vocab#usesFeature> <http://lsq.aksw.org/vocab#$f> . }"

count=$(curl -sG "$ENDPOINT" \
--data-urlencode "query=$query" \
-H "Accept: text/csv" | tail -n 1)

echo "$i,$f,$count" >> results.csv
((i++))
done
