<?php

include '_common.php';

$uuid = @$_GET['uuid'];

if (!$uuid) {
	die('No UUID');
}

$job = get_job($uuid);

if (!$job) {
	die('Failed to get job!');
}

$status = get_job_status($job);

?>

<!DOCTYPE html>
<html>
<head>
	<meta charset="utf-8">
	<meta name="viewport" content="width=device-width, initial-scale=1">
	<?php if ($status != 'Done' && $status != 'Failed') : ?><meta http-equiv="refresh" content="2"> <?php endif; ?>
	<title>Job <?=$job->name?></title>
</head>
<body>
	<h2>Job: <?=$job->name?></h2>
	<h3>Status: <?=$status?></h3>
	<pre>
<?=$job->log?>
	</pre>
	<details>
		<summary>Job Data</summary>
		<pre>
<?=print_r($job, true)?>
		</pre>
	</details>
</body>
</html>