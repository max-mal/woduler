<?php

include '_common.php';

function main()
{
	$url = isset($_POST['url'])? $_POST['url']: '';
	$format = @$_POST['format'];

	if (!$url) {
		die('URL was not provided. Nothing to do!');
	}

	$job = create_yt_download_job($url, $format);
	if (!$job->uuid) {
		die('Failed to create download job');
	}

	header('Location: job.php?uuid=' . $job->uuid);
}

main();
