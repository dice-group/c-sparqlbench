# DELETE DATA - Delete additional triples from default graph

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

DELETE DATA {
    wd:Q30 rdfs:label "United States"@en .
    wd:Q30 wdt:P31 wd:Q6256 .
}
