*** Settings ***
Library    ../../../liquid_handler_library.py    ${CAPACITY_UL}

*** Variables ***
${CAPACITY_UL}    200

*** Keywords ***
Initialize With Plate
    Initialize
    Pick Up Plate
    Place Plate    deck

Plate Should Be At
    [Arguments]    ${location}
    ${status}=    Get System Status
    Should Be Equal    ${status}[plate_location]    ${location}

Arm Should Be At
    [Arguments]    ${station}
    ${status}=    Get System Status
    Should Be Equal    ${status}[arm_station]    ${station}

Load Tip
    [Arguments]    ${volume_ul}
    Pick Up Tip
    Aspirate    ${volume_ul}

Tip Should Contain
    [Arguments]    ${expected_ul}
    ${status}=    Get System Status
    Should Be Equal    ${status}[has_tip]    ${True}
    Should Be Equal As Integers    ${status}[volume_ul]    ${expected_ul}

Tip Should Be Detached
    ${status}=    Get System Status
    Should Be Equal    ${status}[has_tip]    ${False}
    Should Be Equal As Integers    ${status}[volume_ul]    0

System State Should Be
    [Arguments]    ${expected_state}
    ${status}=    Get System Status
    Should Be Equal    ${status}[state]    ${expected_state}
