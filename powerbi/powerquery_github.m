// Power Query (Get Data ▸ Blank query ▸ Advanced editor). Repeat for each CSV in powerbi/star_schema_csv/.
// Loading from a PUBLIC GitHub raw URL needs NO gateway, so Scheduled refresh works in the Power BI Service (credentials: Anonymous).
// Replace YOUR-USER / YOUR-REPO.
let
    Source  = Csv.Document(Web.Contents("https://raw.githubusercontent.com/Sokcheatsrorng/YOUR-REPO/main/powerbi/star_schema_csv/fact_survey_response.csv"),
                           [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Promoted, {{"response_key", Int64.Type}, {"date_key", Int64.Type}, {"dropout_risk", Int64.Type},
                                                   {"stress_index", type number}, {"support_index", type number}})
in
    Typed
