# INSERT DATA - Insert data into multiple graphs simultaneously

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

INSERT DATA {
    GRAPH <http://example.org/default> {
        wd:Q5 rdfs:label "Human"@en ;
              wdt:P31 wd:Q6581097 .
    }
    
    GRAPH <http://example.org/g2> {
        wd:Q30 rdfs:label "United States"@en ;
               wdt:P31 wd:Q6256 .
    }
    
    GRAPH <http://example.org/g3> {
        wd:Q145 rdfs:label "United Kingdom"@en ;
                wdt:P31 wd:Q6256 .
    }
}
