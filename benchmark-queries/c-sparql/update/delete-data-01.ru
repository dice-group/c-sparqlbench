# DELETE DATA - Simple delete of specific triples from default graph

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

DELETE DATA {
    wd:Q5 rdfs:label "Human"@en .
    wd:Q5 wdt:P31 wd:Q6581097 .
}
