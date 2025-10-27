$(document).ready(function(){
	// I could have fetched all data in one json and use that json in 
	// all ajax calls, but that would mean a hard time modifying values to 
	// test each ajax call. Also, now each ajax call is extensible.

    var currently_selected_dept = $("#dept").val();

    if( currently_selected_dept !== "26" ){
        $("#client_sel option[value='NF_GENERIQUE']").remove();
        $('#id_end_date').hide();
//        $('#id_create_job').show();
        $('#save_log').hide();
    }

    $("#dept").on("change", function(){
        var currently_selected_dept = $("#dept").val();
        var optionExists = ( $("#client_sel option[value='NF_GENERIQUE']").length  > 0 );
        if( currently_selected_dept === "26" && !optionExists ){
            $('#client_sel').append("<option value='NF_GENERIQUE'>NF_GENERIQUE</option>");
            $('#client_sel').selectpicker('refresh');
            $("#client_sel").val('NF_GENERIQUE').trigger('change');
//            $("#client_sel").attr('disabled', true);
//            $('#id_end_date').show();
        }else{
            $("#client_sel option[value='NF_GENERIQUE']").remove();
            $('#client_sel').selectpicker('refresh');
            $("#id_project").val('');
            $("#id_number").val('');
            $("#id_title").val('');
            $('#id_end_date').hide();
        }
    });


	clear(project_p=1, number_p=1, title_p=1);

	// On page load, get the department's cost catetories.
	function get_costcats(){
		$.ajax({
			url: '/savelogs/getcostcats/',
			type: 'post',
			traditional: 'true',
			data: {
				dept: $("#dept").val(),
				client: $("#client_sel").val(),
				csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
			},
			success: function(data){
				$("#costcat_div").html(data);
				$("#costcat_sel").selectpicker('refresh');
			}
		});
	}
	
	get_costcats();
	$("#dept").on("change", function(){ get_costcats() });
	$("#client_sel").on("change", function(){ get_costcats() });

	// Get projects and site on client select.
	$("#client_sel").on("change", function(){
		var client = $("#client_sel").val();

		clear(project_p=1, number_p=1, title_p=1);
        
        if( client === "NF_GENERIQUE"){
            $("#id_project").val('PROJET_NF');
            $("#id_number").val('JOB_NF');
            $("#id_title").val('REF_NF');
        }
        else{
            $.ajax({
                url: '/savelogs/getprojects/',
                type: 'post',
                traditional: 'true',
                data: {
                    client: client,
                    csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
                },
                success: function(data){
                    $("#project_div").html(data);
                    $("#project_sel").selectpicker('refresh');
                    get_refs();
                    get_jobs();
                }
            })

            $.ajax({
                url: '/savelogs/getsite/',
                type: 'post',
                traditional: 'true',
                data: {
                    client: client,
                    csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
                },
                success: function(data){
                    $("#site_div").html(data);
                }
            })
        }

		check_data();
	});

	// Assign new site to client.
	$(document).on('change', "#sites_sel", function(){
		var client = $("#client_sel").val();

		if(client != '')
		{	
			var site = $("#sites_sel").val();

			$.ajax({
				url: '/savelogs/linksite/',
				type: 'post',
				traditional: 'true',
				data: {
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val(),
					client: client,
					site: site
				},
				success: function(data){

				}
			});
		}
	});



	function clear(project_p=0, number_p=0, title_p=0){
		if(project_p==1)
		{
			$("#project_sel").val('');
			$("#id_project").val('');
			$("#project_sel").selectpicker('refresh');
		}

		if(number_p==1)
		{
			$("#job_sel").val('');
			$("#id_number").val('');
			$("#job_sel").selectpicker('refresh');
		}

		if(title_p==1)
		{
			$("#title_sel").val('');
			$("#id_title").val('');
			$("#title_sel").selectpicker('refresh');
		}
	}

	// Get all refs belonging to project on project select.
	function get_refs(){
		$("#project_sel").on("change", function(){
			var client = $("#client_sel").val();
			var project = $("#project_sel").val();
			
			clear(project_p=0, number_p=1, title_p=1);

			$("#id_project").val(project);

			$.ajax({
				url: '/savelogs/getrefs/',
				type: 'post',
				traditional: 'true',
				data: {
					client: client,
					project: project,
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
				},
				success: function(data){
					$("#title_div").html(data);
					$("#title_sel").selectpicker('refresh');
					get_job_by_ref();
				}
			})

			check_data();
		});
	}

	// Get all jobs belonging to project on project select.
	function get_jobs(){
		$("#project_sel").on("change", function(){
			var client = $("#client_sel").val();
			var project = $("#project_sel").val();

			$.ajax({
				url: '/savelogs/getjobs/',
				type: 'post',
				traditional: 'true',
				data: {
					client: client,
					project: project,
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
				},
				success: function(data){
					$("#number_div").html(data);
					$("#job_sel").selectpicker('refresh');
					get_ref_by_job();
				}
			})
		});
	}

	// When client and project are selected, display job on ref select.
	// one job number is always associated with one ref.
	function get_job_by_ref(){
		$("#title_sel").on("change", function(){
			var client = $("#client_sel").val();
			var project = $("#project_sel").val();
			var title = $("#title_sel").val();

			$("#id_title").val(title);

			$.ajax({
				url: '/savelogs/getjobbyref/',
				type: 'post',
				traditional: 'true',
				data: {
					client: client,
					project: project,
					title: title,
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
				},
				success: function(data){
					$("#number_div").html(data);
					$("#job_sel").selectpicker('refresh');
					check_data();
				}
			})

		});
	}

	// When client and project are selected, display ref on job select.
	// one job number is always associated with one ref.
	function get_ref_by_job(){
		$("#job_sel").on("change", function(){
			var client = $("#client_sel").val();
			var project = $("#project_sel").val();
			var job = $("#job_sel").val();

			$("#id_number").val(job);

			$.ajax({
				url: '/savelogs/getrefbyjob/',
				type: 'post',
				traditional: 'true',
				data: {
					client: client,
					project: project,
					job: job,
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
				},
				success: function(data){
					$("#title_div").html(data);
					$("#title_sel").selectpicker('refresh');
					check_data();
				}
			})

		});
	}

	// Check if job number exists and if so, display save logs button.
	function check_data(){
		var client = $("#client_sel").val();
		var project = $("#id_project").val();
		var job = $("#id_number").val();
		var title = $("#id_title").val();

		$.ajax({
			url: '/savelogs/checkdata/',
			type: 'post',
			traditional: 'true',
			data: {
				client: client,
				project: project,
				job: job,
				title: title,
				csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val()
			},
			success: function(data){
				$("#action_div").html(data);
			}
		});
	}

	// Check if job exists on data insert in job_number field.
	function onkeyupjob(){
		// Get data using only job + client.
		$("#id_number").on("keyup", function(){
			var client = $("#client_sel").val();
			
			if( client == '' )
			{
				alert('Merci de choisir un client d\'abord');
			}
			else
			{
				var job = $("#id_number").val();
		
				if(job=='')
				{
					clear(project_p=0, number_p=0, title_p=1);
					$("#id_date").val('');
					$("#time").val('');
					$("#costcat_sel").val("");
					$("#time").selectpicker('refresh');
					$("#costcat_sel").selectpicker('refresh');
				}
				else
				{
					$.ajax({
						url : '/savelogs/fetch/',
						type: 'post',
						traditional: 'true',
						data: {
							csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val(),
							client: client,
							number: job
						},
						success: function(data){

							if(data.project !== undefined)
							{
								$("#id_project").val(data.project);
							}
							
							$("#id_title").val(data.title);
							check_data();
						}
					});
				}
			}
			check_data();
		});
	}

	onkeyupjob();

	$("#id_project").on("keyup", function(){
		check_data();
	});

	$("#id_title").on("keyup", function(){
		check_data();
	});
	
	$(document).on('click', "#save_log", function(){
		save_logs();
	});

	$(document).on('change', '#costcat_sel', function(){
		$("#missed_costcat").slideUp();
		var costcat_value = $("#costcat_sel").val();

        if( costcat_value == '07:Absence' ){
            $("#id_end_date").show();
        }else{
            $("#id_end_date").hide();
        }
	});

	$(document).on('change', '#time', function(){
		$("#missed_time").slideUp();
	});

	$(document).on('click keyup change', '#id_date', function(){

		if($("#id_date").val() != '')
		{
			$("#missed_date").slideUp();
		}
		else
		{
			$("#missed_date").slideDown();
		}
	
	});

	$(document).on('click', "#create_job", function(){
		create_job();
	});

	function save_logs(){
		var dept = $("#dept").val();
		var user = $.trim($("#user").text());
		var client = $("#client_sel").val();
		var project = $("#id_project").val();
		var number = $("#id_number").val();
		var title = $("#id_title").val();
		var costcat = $("#costcat_sel").val();
		var date = $("#id_date").val();
		var end_date = $("#id_end_date").val();
		var comment = $("#id_comment").val();
		var bt = $("#time").val();

		if(costcat != '' && date != '' && bt != '')
		{
			$.ajax({
				url: '/savelogs/save/',
				type: 'post',
				traditional: 'true',
				data:{
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val(),
					dept: dept,
					user: user,
					project: project,
					number: number,
					title: title,
					costcat: costcat,
					date: date,
					end_date: end_date,
					comment: comment,
					bt: bt,
					client: client
				},
				success: function(data){
					alert(data.message)
					if(data.message=='logs sauvegarder' || data.message=='done')
					{
						clear(project_p=1, number_p=1, title_p=1);
						$("#id_date").val('');
						$("#id_end_date").val('');
						$("#id_comment").val('');
						$("#time").val('');
						$("#client_sel").val('');
						$("#costcat_sel").val('');

						$("#id_end_date").hide();
						
						$("#client_sel").selectpicker('refresh');
						$("#time").selectpicker('refresh');
						$("#costcat_sel").selectpicker('refresh');
					}
					check_data();
				}
			});
		}
		else
		{
			if(costcat == '')
			{
				$("#missed_costcat").slideDown();
			}

			if(date == '')
			{
				$("#missed_date").slideDown();
			}

			if(bt == '')
			{
				$("#missed_time").slideDown();
			}
		}
	}

	function create_job(){
		var client = $("#client_sel").val();
		var project = $("#id_project").val();
		var number = $("#id_number").val();
		var title = $("#id_title").val();

		if(number  == '' || title == '')
		{
			alert('JOB_NUMBER et / ou RÉFÉRENCE est vide !!');
		}
		else
		{
			$.ajax({
				url: '/savelogs/create/',
				type: 'post',
				traditional: 'true',
				data:{
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val(),
					client: client,
					project: project,
					number: number,
					title: title
				},
				success: function(data){
					alert(data.project);
					alert(data.job);
					check_data();
				}
			});
		}
	}

	$("#create_client").on("click", function(){
		var new_client = $("#id_client").val();
		
		if(new_client != '')
		{
			$.ajax({
				url: '/savelogs/createclient/',
				type: 'post',
				traditional: 'true',
				data: {
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val(),
					client: new_client
				},
				success: function(data){
					alert(data.client);
					$("#id_client").val('');
					location.reload(true);
				}
			});
		}
	})

	$("#create_site").on("click", function(){
		var new_site = $("#id_name").val();

		if(new_site != '')
		{
			$.ajax({
				url: '/savelogs/createsite/',
				type: 'post',
				traditional: 'true',
				data: {
					csrfmiddlewaretoken: $("input[name='csrfmiddlewaretoken']").val(),
					site: new_site
				},
				success: function(data){
					alert(data.site)
					$("#id_name").val('');
					location.reload(true);
				}
			});
		}
	});
});