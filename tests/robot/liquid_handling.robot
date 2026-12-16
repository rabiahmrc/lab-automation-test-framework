*** Settings ***
Documentation    System tests for the simulated liquid handler. All volumes are in microlitres.
Resource         resources/liquid_handling.resource
Test Setup       Initialize
Test Teardown    Reset

*** Test Cases ***
Dispense In Two Parts And Eject The Empty Tip
    [Tags]    smoke
    Load Tip    100
    Dispense    40
    Tip Should Contain    60
    Dispense    60
    Tip Should Contain    0
    Eject Tip
    Tip Should Be Detached

Consecutive Transfers Start With An Empty Tip
    [Tags]    integration
    FOR    ${volume_ul}    IN    1    ${CAPACITY_UL}    50
        Pick Up Tip
        Tip Should Contain    0
        Aspirate    ${volume_ul}
        Tip Should Contain    ${volume_ul}
        Dispense    ${volume_ul}
        Eject Tip
        Tip Should Be Detached
    END

A Full Tip Rejects One More Microlitre
    [Tags]    boundary
    Load Tip    ${CAPACITY_UL}
    Run Keyword And Expect Error    ValueError: Aspiration would exceed pipette capacity.
    ...    Aspirate    1
    Tip Should Contain    ${CAPACITY_UL}
    Dispense    ${CAPACITY_UL}
    Tip Should Contain    0

Zero Volume Is Rejected Without Losing Liquid
    [Tags]    invalid-input
    Load Tip    50
    Run Keyword And Expect Error    ValueError: Volume must be greater than zero.
    ...    Dispense    0
    Tip Should Contain    50
