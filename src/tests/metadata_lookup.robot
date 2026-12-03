*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser

*** Test Cases ***
Lookup Fills Article Form Fields
    Homepage
    Click  text="Lisää viite"
    Select Options By  id=reference_type  value  article
    Select Options By  id=identifier_type  value  doi
    Fill Text  id=identifier  10.1234/example
    Evaluate JavaScript  ${None}
    ...  () => {
    ...      window.fetch = async () => new Response(
    ...          JSON.stringify({
    ...              title: "Test article",
    ...              author: "Test author",
    ...              year: "2024",
    ...              journal: "Test journal",
    ...          }),
    ...          {status: 200, headers: {"Content-Type": "application/json"}},
    ...      );
    ...  }

    Click  id=lookup-button
    Wait Until Keyword Succeeds  5s  100ms
    ...  Get Text  id=lookup-status  ==  Viitteen tiedot haettiin.
    Get Property  id=title  value  ==  Test article
    Get Property  id=author  value  ==  Test author
    Get Property  id=year  value  ==  2024
    Get Property  id=journal  value  ==  Test journal
