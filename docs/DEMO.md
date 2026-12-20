# Fault and recovery walkthrough

Start the API and HMI using the README, then open http://localhost:5173.

1. Press **START**. The cell enters STARTING, sounds the warning horn,
   then enters RUNNING. Parts enter the belt and pass through the station.
2. Press **OPEN GUARD**. The safety chain drops, the motor stops, the cell
   enters FAULTED, and a critical `GUARD_OPEN` alarm appears.
3. Press **CLOSE GUARD**, then **ACK ALL**. Removing the condition and
   acknowledging the alarm do not automatically restart the conveyor.
4. Press **RESET**. After RESETTING, the cell returns to STOPPED.
5. Press **START** to resume production. Check the event log for the full
   transition sequence and the ladder viewer for the restored safety chain.

![Guard fault](screenshots/guard-fault.png)

[Recorded browser demonstration](demo.mp4), accelerated 2.5×. The dashboard
screenshots and recording show the running software with simulated parts.
