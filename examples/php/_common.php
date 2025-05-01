<?php

ini_set('display_errors', 1);
ini_set('display_startup_errors', 1);
error_reporting(E_ALL);

$api_token = 'your_token_here';
$api_url = 'http://127.0.0.1:9000/api';

function create_job($spec)
{
	global $api_url, $api_token;

	$url = "$api_url/jobs?token=$api_token";

	$data = [
		'name' => 'download-job-' . uniqid(),
		'spec' => $spec,
	];

	$opts = [
		'http' => [
			'method' => 'POST',
			'header' => 'Content-type: application/json',
			'content' => json_encode($data),
		]
	];

	$context = stream_context_create($opts);
	$reponse = @file_get_contents($url, false, $context);

	return @json_decode($reponse);
}

function create_download_job($downloadUrl)
{
	return create_job([
		'type' => 'node',
		'command' => 'aria2c',
		'args' => [
			'-x', '4',
			'-j', '4',
			'-d', '/shared_folder',
			$downloadUrl,
		],
		'requirements' => (object)[
			'and' => [
				'tags__contains' => 'share', // worker tags contains 'share'
				'tags__contains' => 'aria2c', // worker tags contains 'aria2c'
			]
		],
		'requests' => [
			'cpu' => 0.3,
		]
	]);
}

function create_yt_download_job($videoUrl, $format=null)
{

	$args = [
		'--write-subs',
		'--write-auto-subs',
		'--sub-langs', 'ru,en',
	];

	if ($format) {
		$args[] = '-f';
		$args[] = $format;
	}

	$args[] = $videoUrl;

	return create_job([
		'type' => 'node',
		'command' => 'yt-dlp',
		'args' => $args,
		'requirements' => (object)[],
		'requests' => [
			'cpu' => 0.5,
		],
		'workdir' => '/shared_folder/youtube_downloads'
	]);
}

function create_site_download_job($siteUrl, $format=null)
{

	$args = [
		'-m', '-p', '-E',
		'-k', '-np',
		$siteUrl,
	];

	return create_job([
		'type' => 'node',
		'command' => 'wget',
		'args' => $args,
		'requirements' => (object)[],
		'requests' => [
			'cpu' => 0.2,
		],
		'workdir' => '/shared_folder'
	]);
}

function get_job($uuid)
{
	global $api_url, $api_token;
	$url = "$api_url/jobs/$uuid?token=$api_token";

	$response = @file_get_contents($url);
	return @json_decode($response);
}

function get_job_status($job)
{
	switch ($job->status) {
		case 0:
			return 'Scheduled';

		case 1:
			return 'Running';

		case 2:
			return 'Done';

		case 3:
			return 'Stuck';

		case 4:
			return 'Canceling';

		case 5:
			return 'Canceled';

		case 6:
			return 'Worker Failed';

		case 7:
			return 'Failed';

		default:
			return 'Unknown: ' . $job->status;
	}
}