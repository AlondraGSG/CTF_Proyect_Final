<?php

/** Abre el login en PostgreSQL. Sin esto Adminer usa MySQL y el servidor postgres rechaza el puerto. */
class AdminerPostgresDefault extends Adminer\Plugin
{
    public function __construct()
    {
        $method = $_SERVER["REQUEST_METHOD"] ?? "GET";
        if ($method === "GET" && !isset($_GET["pgsql"])) {
            $db = $_GET["db"] ?? "medicore_patients";
            header("Location: /?pgsql=postgres&username=postgres&db=" . rawurlencode((string) $db));
            exit;
        }
    }
}

return new AdminerPostgresDefault();
