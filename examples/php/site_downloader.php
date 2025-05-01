<?php

include '_common.php';

function main()
{
	$url = isset($_POST['url'])? $_POST['url']: '';

	if (!$url) {
		die('URL was not provided. Nothing to do!');
	}

	$job = create_site_download_job($url);
	if (!$job->uuid) {
		die('Failed to create download job');
	}

	header('Location: job.php?uuid=' . $job->uuid);
}

main();
