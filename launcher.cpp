// Firefox-haiway launcher: an application with a signature and the types HTML and http/https links,
// so FileTypes can use it as the preferred application, and with an icon for the Deskbar and the dock.
// It runs the firefox-haiway script with the files or addresses it was given, then quits.
#include <Application.h>
#include <Entry.h>
#include <Message.h>
#include <Path.h>

#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#include <string>
#include <vector>

static const char* kSignature = "application/x-vnd.ablyss-firefox-haiway";
static const char* kScript = "/usr/bin/firefox-haiway";


class Launcher : public BApplication {
public:
	Launcher()
		:
		BApplication(kSignature)
	{
	}

	virtual void ArgvReceived(int32 argc, char** argv)
	{
		for (int32 i = 1; i < argc; i++)
			fArgs.push_back(argv[i]);
	}

	virtual void RefsReceived(BMessage* message)
	{
		entry_ref ref;
		for (int32 i = 0; message->FindRef("refs", i, &ref) == B_OK; i++) {
			BPath path(&ref);
			if (path.InitCheck() == B_OK)
				fArgs.push_back(path.Path());
		}
	}

	virtual void ReadyToRun()
	{
		_Run();
		PostMessage(B_QUIT_REQUESTED);
	}

private:
	void _Run()
	{
		std::string script = kScript;
		if (getenv("FIREFOX_HAIWAY_SCRIPT") != NULL)
			script = getenv("FIREFOX_HAIWAY_SCRIPT");	// for testing
		if (access(script.c_str(), X_OK) != 0) {
			fprintf(stderr, "Firefox-haiway: %s is missing or not executable\n", script.c_str());
			return;
		}

		std::vector<char*> args;
		args.push_back(const_cast<char*>(script.c_str()));
		for (size_t i = 0; i < fArgs.size(); i++)
			args.push_back(const_cast<char*>(fArgs[i].c_str()));
		args.push_back(NULL);

		// Twice, so the browser is nobody's child: the launcher can quit at once
		// and leaves no zombie behind.
		pid_t child = fork();
		if (child < 0)
			return;
		if (child == 0) {
			if (fork() != 0)
				_exit(0);
			setsid();
			int null = open("/dev/null", O_RDWR);
			if (null >= 0) {
				dup2(null, 0);
				dup2(null, 1);
				dup2(null, 2);
			}
			execv(script.c_str(), args.data());
			_exit(127);
		}
		waitpid(child, NULL, 0);
	}

	std::vector<std::string>	fArgs;
};


int
main()
{
	Launcher app;
	app.Run();
	return 0;
}
