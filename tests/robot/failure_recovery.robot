*** Settings ***
Documentation    Verify when a command can be retried and when a reset is required.
Resource         resources/liquid_handling.resource
Test Setup       Initialize With Plate
Test Teardown    Reset
Test Tags        recovery

*** Test Cases ***
Repeated Emergency Stops Preserve The Remaining Volume
    [Tags]    emergency-stop
    Load Tip    50
    Dispense    20
    Emergency Stop
    System State Should Be    stopped
    Tip Should Contain    30
    Emergency Stop
    System State Should Be    stopped
    Run Keyword And Expect Error    Emergency stop active. Reset required.
    ...    Dispense    10
    Tip Should Contain    30
    Reset And Verify Recovery

Reinitialization Cannot Bypass A Hardware Failure
    [Tags]    hardware-error
    Load Tip    50
    Simulate Hardware Error
    System State Should Be    faulted
    Run Keyword And Expect Error    Cannot initialize while system is faulted.
    ...    Initialize
    System State Should Be    faulted
    Run Keyword And Expect Error    Simulated hardware error. Reset required.
    ...    Aspirate    10
    Tip Should Contain    50
    Reset And Verify Recovery

Rejected Commands Allow The Transfer To Finish Without Reset
    [Tags]    invalid-input
    [Template]    Reject Command And Finish Transfer
    Cannot eject a tip containing liquid.                             Eject Tip
    A tip is already attached.                                       Pick Up Tip
    ValueError: Cannot dispense more liquid than the tip contains.    Dispense    51

Repeated Reset Cycles Clear The Previous Tip And Fault
    [Tags]    hardware-error    integration
    FOR    ${volume_ul}    IN    1    50    ${CAPACITY_UL}
        Load Tip    ${volume_ul}
        Simulate Hardware Error
        System State Should Be    faulted
        Reset And Verify Recovery
    END

*** Keywords ***
Reject Command And Finish Transfer
    [Arguments]    ${expected_error}    ${command}    @{args}
    Load Tip    50
    Run Keyword And Expect Error    ${expected_error}    ${command}    @{args}
    System State Should Be    ready
    Tip Should Contain    50
    Dispense    50
    Eject Tip
    Tip Should Be Detached

Reset And Verify Recovery
    Reset
    System State Should Be    uninitialized
    Tip Should Be Detached
    Run Keyword And Expect Error    Initialize the system first.    Pick Up Tip
    Initialize With Plate
    System State Should Be    ready
    # A successful command confirms recovery beyond the state label.
    Load Tip    1
    Tip Should Contain    1
    Dispense    1
    Eject Tip
    Tip Should Be Detached
