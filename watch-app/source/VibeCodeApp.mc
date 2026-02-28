using Toybox.Application;
using Toybox.Timer;
using Toybox.WatchUi;

class VibeCodeApp extends Application.AppBase {
    var pollTimer as Timer.Timer?;

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state as Dictionary?) as Void {
        pollTimer = new Timer.Timer();
        pollTimer.start(method(:onPollTimer), 2000, true);
    }

    function onStop(state as Dictionary?) as Void {
        if (pollTimer != null) {
            pollTimer.stop();
            pollTimer = null;
        }
    }

    function getInitialView() as [Views] or [Views, InputDelegates] {
        var view = new VibeCodeView();
        var delegate = new VibeCodeDelegate(view);
        return [view, delegate];
    }

    function onPollTimer() as Void {
        VibeCodeComms.pollForPending();
    }
}
